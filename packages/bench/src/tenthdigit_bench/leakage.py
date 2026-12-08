"""Leakage tests.

1. No input contains its own code at any level. A description that names its code, in the dotted
   form or as plain digits, gives the answer away. Such mentions are removed from the input before
   anything trains or scores on it, and the count is reported.
2. No validation or test description appears in train after normalization.
3. Near duplicates across the split are counted and reported, not removed.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from tenthdigit_bench.records import LEVELS, Precedent, normalize_text


def _dotted(code: str) -> str:
    parts = [code[:4]] + [code[i : i + 2] for i in range(4, min(len(code), 8), 2)]
    if len(code) > 8:
        parts.append(code[8:])
    return ".".join(parts)


def code_patterns(code: str) -> list[re.Pattern[str]]:
    """Ways a description can name its own code: four or more leading digits, dotted or plain."""
    patterns = []
    for level in (lv for lv in LEVELS if lv >= 4 and lv <= len(code)):
        prefix = code[:level]
        forms = {prefix, _dotted(prefix)}
        alternation = "|".join(re.escape(f) for f in sorted(forms, key=len, reverse=True))
        patterns.append(re.compile(rf"(?<![\d.])(?:{alternation})(?![\d])"))
    return patterns


def names_own_code(p: Precedent) -> bool:
    return any(pattern.search(p.description) for pattern in code_patterns(p.code))


def strip_own_code(p: Precedent) -> Precedent:
    text = p.description
    for pattern in sorted(code_patterns(p.code), key=lambda x: len(x.pattern), reverse=True):
        text = pattern.sub(" ", text)
    return p.model_copy(update={"description": " ".join(text.split()) or "product"})


def exact_overlap(train: Iterable[Precedent], held_out: Iterable[Precedent]) -> list[str]:
    """Row ids of held out rows whose normalized description is also in train."""
    seen = {normalize_text(p.description) for p in train}
    return [p.row_id for p in held_out if normalize_text(p.description) in seen]


def _shingles(text: str, k: int = 3) -> set[str]:
    words = normalize_text(text).split()
    if len(words) < k:
        return {" ".join(words)}
    return {" ".join(words[i : i + k]) for i in range(len(words) - k + 1)}


@dataclass(frozen=True)
class NearDuplicate:
    held_out_id: str
    train_id: str
    jaccard: float


def near_duplicates(
    train: Sequence[Precedent], held_out: Sequence[Precedent], threshold: float = 0.8
) -> list[NearDuplicate]:
    """Pairs whose word shingles overlap at or above the threshold. Counted, never removed."""
    index: dict[str, set[int]] = {}
    shingles = [_shingles(p.description) for p in train]
    for i, sh in enumerate(shingles):
        for s in sh:
            index.setdefault(s, set()).add(i)
    found: list[NearDuplicate] = []
    for p in held_out:
        mine = _shingles(p.description)
        candidates: dict[int, int] = {}
        for s in mine:
            for i in index.get(s, ()):
                candidates[i] = candidates.get(i, 0) + 1
        best: NearDuplicate | None = None
        for i, shared in candidates.items():
            jaccard = shared / len(mine | shingles[i])
            if jaccard >= threshold and (best is None or jaccard > best.jaccard):
                best = NearDuplicate(p.row_id, train[i].row_id, round(jaccard, 4))
        if best is not None:
            found.append(best)
    return found
