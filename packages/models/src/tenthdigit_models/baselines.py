"""Phase 1 baselines. None calls a model.

- most_common: the most common code in train, for every row.
- tfidf_linear: TF-IDF words and character n grams with a linear model per level (heading, six
  digits, full code), decoded so the full code agrees with the chosen heading where it can.
- nearest_precedents: BM25 over train descriptions; the codes of the nearest precedents, in order.
- schedule_search: BM25 over the description path of every line that can be declared on the as of
  date (a line with no children in force, outside chapters 98 and 99).

Each returns ranked candidate codes per row. The floor service uses the last two.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Sequence
from datetime import date

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion
from tenthdigit_bench.records import Precedent
from tenthdigit_precedents.bm25 import BM25
from tenthdigit_schedule.store import Store


def most_common(train: Sequence[Precedent], k: int = 5) -> list[str]:
    return [code for code, _ in Counter(p.code for p in train).most_common(k)]


class NearestPrecedents:
    def __init__(self, train: Sequence[Precedent]) -> None:
        self.train = list(train)
        self.index = BM25([p.description for p in self.train])

    def neighbours(self, description: str, k: int = 10) -> list[tuple[Precedent, float]]:
        return [(self.train[i], s) for i, s in self.index.top(description, k)]

    def rank(self, description: str, k: int = 5) -> list[str]:
        ranked: list[str] = []
        for p, _ in self.neighbours(description, k * 4):
            if p.code not in ranked:
                ranked.append(p.code)
            if len(ranked) == k:
                break
        return ranked


class ScheduleSearch:
    def __init__(self, store: Store, as_of: date) -> None:
        self.as_of = as_of
        lines = store.db.execute(
            """
            SELECT code, path FROM line_versions
            WHERE valid_from <= $as_of AND (valid_to IS NULL OR valid_to > $as_of)
              AND substr(code, 1, 2) NOT IN ('98', '99') AND length(code) >= 8
            ORDER BY code
            """,
            {"as_of": as_of},
        ).fetchall()
        codes = [str(c) for c, _ in lines]
        code_set = set(codes)
        leaves = [(c, p) for c, p in lines if not _children_hint(c, code_set)]
        self.codes = [str(c) for c, _ in leaves]
        self.paths = [" ".join(json.loads(p)) for _, p in leaves]
        self.index = BM25(self.paths)

    def rank(self, description: str, k: int = 5) -> list[str]:
        return [self.codes[i] for i, _ in self.index.top(description, k)]


def _children_hint(code: str, codes: set[str]) -> list[str]:
    if len(code) == 10:
        return []
    return [code + f"{n:02d}" for n in range(100) if code + f"{n:02d}" in codes]


class TfidfLinear:
    def __init__(self, train: Sequence[Precedent], seed: int = 0) -> None:
        texts = [p.description for p in train]
        self.features = FeatureUnion(
            [
                ("words", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
                (
                    "chars",
                    TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3, sublinear_tf=True),
                ),
            ]
        )
        x = self.features.fit_transform(texts)
        self.models = {}
        for level in (4, 6, 10):
            y = [p.code[:level] for p in train]
            model = LogisticRegression(max_iter=300, C=4.0, random_state=seed)
            model.fit(x, y)
            self.models[level] = model

    def rank(self, description: str, k: int = 5) -> list[str]:
        x = self.features.transform([description])
        full = self.models[10]
        probs = full.predict_proba(x)[0]
        heading_model = self.models[4]
        heading_probs = dict(zip(heading_model.classes_, heading_model.predict_proba(x)[0], strict=True))
        joint = np.array(
            [p * heading_probs.get(str(code)[:4], 0.0) for code, p in zip(full.classes_, probs, strict=True)]
        )
        order = np.argsort(-joint)[:k]
        return [str(full.classes_[i]) for i in order]
