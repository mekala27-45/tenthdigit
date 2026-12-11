"""The three estimators of the plan, each with an interval over units.

Question one: the value weighted gap between the effective and the statutory rate.
Question two: an event study with unit and month effects on a balanced panel, with a pre trend test
and a placebo.
Question three: the change in an origin's share of a family, split into a within and a between part,
with a jackknife interval over lines.

All take plain numpy arrays, so the same code runs on the study simulator and on trade statistics.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray
from scipy import stats

Array = NDArray[np.float64]
Ints = NDArray[np.int64]
LEVEL = 0.95


@dataclass(frozen=True)
class Estimate:
    value: float
    low: float
    high: float

    def holds(self, x: float) -> bool:
        return self.low <= x <= self.high

    @property
    def excludes_zero(self) -> bool:
        return not self.holds(0.0)


def interval(point: float, draws: Array) -> Estimate:
    a = (1 - LEVEL) / 2
    lo, hi = np.quantile(draws, [a, 1 - a])
    return Estimate(float(point), float(lo), float(hi))


def resample(rng: np.random.Generator, n: int) -> Ints:
    return rng.integers(0, n, size=n)


# Question one


def rate_gap(unit: Ints, value: Array, duty: Array, statutory: Array) -> float:
    """Calculated duty over value, less the statutory rate, weighted by value."""
    del unit
    effective = np.divide(duty, value, out=np.zeros_like(duty), where=value > 0)
    return float(np.sum(value * (effective - statutory)) / np.sum(value))


def gap(
    unit: Ints, value: Array, duty: Array, statutory: Array, rng: np.random.Generator, draws: int
) -> Estimate:
    point = rate_gap(unit, value, duty, statutory)
    units = np.unique(unit)
    rows = [np.flatnonzero(unit == u) for u in units]
    out = np.empty(draws)
    for d in range(draws):
        take = np.concatenate([rows[i] for i in resample(rng, len(units))])
        out[d] = rate_gap(unit[take], value[take], duty[take], statutory[take])
    return interval(point, out)


# Question two

LEADS = 6
LAGS = 6
ANTICIPATION = (-3, -2, -1)
PRE_TREND = (-6, -5, -4)


def event_times() -> list[int]:
    return [k for k in range(-LEADS, LAGS + 1)]


def dummies(event: Array, months: int) -> Array:
    """Unit by month by event time indicators. event holds the month of the change, or nan."""
    ks = event_times()
    t = np.arange(months)[None, :]
    rel = t - event[:, None]
    out = np.zeros((len(event), months, len(ks)))
    for j, k in enumerate(ks):
        hit = rel >= k if k == LAGS else rel == k
        out[:, :, j] = np.where(np.isnan(rel), False, hit)
    return out


def within(x: Array) -> Array:
    """Remove unit and month means from a balanced panel, the last two axes being unit and month."""
    return x - x.mean(axis=1, keepdims=True) - x.mean(axis=0, keepdims=True) + x.mean(axis=(0, 1))


def coefficients(y: Array, event: Array) -> Array:
    d = dummies(event, y.shape[1])
    yt = within(y).reshape(-1)
    xt = np.stack([within(d[:, :, j]) for j in range(d.shape[2])], axis=-1).reshape(-1, d.shape[2])
    beta, *_ = np.linalg.lstsq(xt, yt, rcond=None)
    return beta


@dataclass(frozen=True)
class EventStudy:
    times: tuple[int, ...]
    estimates: tuple[Estimate, ...]
    pre_trend_p: float

    def at(self, k: int) -> Estimate:
        return self.estimates[self.times.index(k)]


def event_study(y: Array, event: Array, rng: np.random.Generator, draws: int) -> EventStudy:
    """y is units by months of log quantity; event the month of each unit's change, or nan."""
    point = coefficients(y, event)
    boot = np.empty((draws, len(point)))
    for d in range(draws):
        take = resample(rng, y.shape[0])
        boot[d] = coefficients(y[take], event[take])
    times = tuple(event_times())
    pre = [times.index(k) for k in PRE_TREND]
    # The joint test uses a jackknife covariance over units. A bootstrap covariance, with a chi
    # squared or a bootstrap p value, rejected too often on the simulator.
    units = y.shape[0]
    reps = np.array([coefficients(np.delete(y, g, 0), np.delete(event, g))[pre] for g in range(units)])
    spread = reps - reps.mean(axis=0)
    cov = (units - 1) / units * spread.T @ spread
    b = point[pre]
    p = float(stats.chi2.sf(float(b @ np.linalg.pinv(cov) @ b), len(pre)))
    return EventStudy(
        times=times,
        estimates=tuple(interval(point[j], boot[:, j]) for j in range(len(point))),
        pre_trend_p=p,
    )


def placebo(y: Array, event: Array, shift: int = 12) -> tuple[Array, Array]:
    """The panel for the placebo: each treated unit's date moved shift months earlier. A treated
    unit whose moved date leaves fewer than six months before it is dropped, not turned into a
    comparison unit, since its real change would sit in the comparison group."""
    moved = event - shift
    keep = np.isnan(event) | (moved >= LEADS)
    return y[keep], moved[keep]


# Question three


def shift_share(before: Array, after: Array, origin: int) -> tuple[float, float, float]:
    """before and after are lines by origins of value. The change in the origin's share of the
    family, its within part and its between part, with midpoint weights so the parts add up."""
    w0, w1 = before.sum(axis=1) / before.sum(), after.sum(axis=1) / after.sum()
    s0 = np.divide(
        before[:, origin], before.sum(axis=1), out=np.zeros(len(before)), where=before.sum(axis=1) > 0
    )
    s1 = np.divide(after[:, origin], after.sum(axis=1), out=np.zeros(len(after)), where=after.sum(axis=1) > 0)
    change = float(np.sum(w1 * s1) - np.sum(w0 * s0))
    inside = float(np.sum((w0 + w1) / 2 * (s1 - s0)))
    mix = float(np.sum((w1 - w0) * (s0 + s1) / 2))
    return change, inside, mix


def origin_shift(before: Array, after: Array, origin: int) -> tuple[Estimate, Estimate, Estimate]:
    """The change, within and between parts, each with a jackknife interval over lines and a t
    quantile on one less than the number of lines. A family has a few dozen lines, too few for a
    percentile bootstrap to cover as it should."""
    n = len(before)
    point = np.array(shift_share(before, after, origin))
    reps = np.array([shift_share(np.delete(before, i, 0), np.delete(after, i, 0), origin) for i in range(n)])
    se = np.sqrt((n - 1) / n * ((reps - reps.mean(axis=0)) ** 2).sum(axis=0))
    half = float(stats.t.ppf(1 - (1 - LEVEL) / 2, n - 1)) * se
    parts = [
        Estimate(float(point[i]), float(point[i] - half[i]), float(point[i] + half[i])) for i in range(3)
    ]
    return parts[0], parts[1], parts[2]
