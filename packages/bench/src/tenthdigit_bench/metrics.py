"""Metrics, each with a bootstrap interval.

Two hundred test rows is a small test, so every Track A figure carries a percentile bootstrap
interval with a fixed seed. Metrics: exact match at 2, 4, 6, 8 and 10 digits; top 3 and top 5 at the
heading; a distance on the hierarchy; results by chapter; and coverage with accuracy when the system
may abstain.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

from tenthdigit_bench.records import LEVELS

BOOTSTRAP_SEED = 7
BOOTSTRAP_RESAMPLES = 2_000


@dataclass(frozen=True)
class Prediction:
    row_id: str
    truth: str
    ranked: tuple[str, ...]
    abstained: bool = False

    @property
    def top(self) -> str | None:
        return self.ranked[0] if self.ranked else None


@dataclass(frozen=True)
class Estimate:
    value: float
    low: float
    high: float
    n: int


def match_at(p: Prediction, level: int) -> bool:
    return p.top is not None and len(p.truth) >= level and p.top[:level] == p.truth[:level]


def heading_in_top(p: Prediction, k: int) -> bool:
    headings: list[str] = []
    for code in p.ranked:
        if code[:4] not in headings:
            headings.append(code[:4])
        if len(headings) == k:
            break
    return p.truth[:4] in headings


def hierarchy_distance(p: Prediction) -> int:
    """Levels between the answer and the truth: 0 when exact, 5 when even the chapter differs."""
    if p.top is None:
        return len(LEVELS)
    shared = sum(1 for level in LEVELS if match_at(p, level))
    return len(LEVELS) - shared


def bootstrap(
    values: Sequence[float], *, seed: int = BOOTSTRAP_SEED, resamples: int = BOOTSTRAP_RESAMPLES
) -> Estimate:
    arr = np.asarray(values, dtype=float)
    if arr.size == 0:
        raise ValueError("no values to estimate from")
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, arr.size, size=(resamples, arr.size))
    means = arr[draws].mean(axis=1)
    return Estimate(
        value=float(arr.mean()),
        low=float(np.percentile(means, 2.5)),
        high=float(np.percentile(means, 97.5)),
        n=int(arr.size),
    )


def score(predictions: Sequence[Prediction]) -> dict[str, Estimate]:
    """Every headline metric over all rows; an abstention counts as wrong here."""
    if not predictions:
        raise ValueError("no predictions to score")
    out: dict[str, Estimate] = {}
    for level in LEVELS:
        out[f"exact_{level}"] = bootstrap(
            [float(match_at(p, level) and not p.abstained) for p in predictions]
        )
    for k in (3, 5):
        out[f"heading_top{k}"] = bootstrap([float(heading_in_top(p, k)) for p in predictions])
    out["hierarchy_distance"] = bootstrap([float(hierarchy_distance(p)) for p in predictions])
    return out


def selective(predictions: Sequence[Prediction], level: int = 10) -> dict[str, float]:
    """Coverage and accuracy on the rows the system chose to answer."""
    answered = [p for p in predictions if not p.abstained]
    coverage = len(answered) / len(predictions) if predictions else 0.0
    accuracy = sum(match_at(p, level) for p in answered) / len(answered) if answered else 0.0
    return {"coverage": coverage, "accuracy_answered": accuracy, "answered": float(len(answered))}


def by_chapter(predictions: Sequence[Prediction], level: int = 10) -> dict[str, dict[str, float]]:
    groups: dict[str, list[Prediction]] = {}
    for p in predictions:
        groups.setdefault(p.truth[:2], []).append(p)
    return {
        chapter: {"n": float(len(ps)), "accuracy": sum(match_at(p, level) for p in ps) / len(ps)}
        for chapter, ps in sorted(groups.items())
    }


def subset(predictions: Sequence[Prediction], keep: Callable[[Prediction], bool]) -> list[Prediction]:
    return [p for p in predictions if keep(p)]
