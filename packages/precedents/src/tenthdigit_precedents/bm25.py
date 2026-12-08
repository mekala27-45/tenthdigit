"""A small BM25 index over short documents, in plain numpy and scipy.

Used twice: over precedent descriptions (the nearest precedents baseline and the floor) and over
schedule description paths (the schedule search baseline). Tokens are lower case words of two or
more letters or digits; a short stop list removes words that carry no product meaning.
"""

from __future__ import annotations

import math
import re
from collections.abc import Sequence

import numpy as np
from scipy import sparse

_TOKEN = re.compile(r"[a-z0-9]{2,}")
STOP = frozenset(
    {
        "the",
        "and",
        "for",
        "with",
        "of",
        "in",
        "to",
        "or",
        "a",
        "an",
        "on",
        "by",
        "as",
        "at",
        "from",
        "other",
        "than",
        "not",
        "nesoi",
        "its",
        "their",
        "this",
        "that",
        "is",
        "are",
        "be",
        "which",
        "such",
        "any",
        "each",
        "kind",
        "used",
        "thereof",
        "parts",
    }
)


def tokens(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if t not in STOP]


class BM25:
    def __init__(self, documents: Sequence[str], k1: float = 1.2, b: float = 0.75) -> None:
        if not documents:
            raise ValueError("an index needs at least one document")
        self.k1, self.b = k1, b
        vocab: dict[str, int] = {}
        rows: list[int] = []
        cols: list[int] = []
        counts: list[float] = []
        lengths = np.zeros(len(documents))
        for i, doc in enumerate(documents):
            toks = tokens(doc)
            lengths[i] = len(toks)
            seen: dict[int, int] = {}
            for tok in toks:
                j = vocab.setdefault(tok, len(vocab))
                seen[j] = seen.get(j, 0) + 1
            for j, c in seen.items():
                rows.append(i)
                cols.append(j)
                counts.append(float(c))
        self.vocab = vocab
        tf = sparse.csr_matrix((counts, (rows, cols)), shape=(len(documents), len(vocab)))
        df = np.asarray((tf > 0).sum(axis=0)).ravel()
        n = len(documents)
        self.idf = np.log(1.0 + (n - df + 0.5) / (df + 0.5))
        avg = lengths.mean() if lengths.mean() > 0 else 1.0
        norm = k1 * (1.0 - b + b * lengths / avg)
        tf = tf.tocoo()
        data = tf.data * (k1 + 1.0) / (tf.data + norm[tf.row])
        self.weights = sparse.csc_matrix((data, (tf.row, tf.col)), shape=tf.shape)

    def scores(self, query: str) -> np.ndarray:
        ids = sorted({self.vocab[t] for t in tokens(query) if t in self.vocab})
        if not ids:
            return np.zeros(self.weights.shape[0])
        part = self.weights[:, ids].multiply(self.idf[ids])
        return np.asarray(part.sum(axis=1)).ravel()

    def top(self, query: str, k: int) -> list[tuple[int, float]]:
        s = self.scores(query)
        if not s.any():
            return []
        k = min(k, len(s))
        idx = np.argpartition(-s, k - 1)[:k]
        ranked = sorted(idx, key=lambda i: (-s[i], i))
        return [(int(i), float(s[i])) for i in ranked if s[i] > 0 and not math.isnan(s[i])]
