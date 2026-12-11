"""The study simulator: data sets with a known answer for each estimator.

Every number here is simulated. The sizes are close to the six families: a few hundred units over
three years of months. Each function returns the data and the true value the estimator should find.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from tenthdigit_study.estimators import Array, Ints

MONTHS = 36


@dataclass(frozen=True)
class Rates:
    unit: Ints
    value: Array
    duty: Array
    statutory: Array
    truth: float


def rates(rng: np.random.Generator, units: int = 200, months: int = MONTHS) -> Rates:
    """Each unit claims a preference on a share of its value, so it pays less than the statutory rate.
    The true gap is the value weighted mean over the population the units are drawn from."""
    statutory_u = rng.choice([0.0, 0.025, 0.05, 0.1, 0.25], size=units)
    claimed_u = rng.beta(2, 5, size=units)
    scale_u = rng.lognormal(12, 1, size=units)
    unit = np.repeat(np.arange(units), months)
    value = scale_u[unit] * rng.lognormal(0, 0.3, size=unit.size)
    statutory = statutory_u[unit].astype(np.float64)
    paid = statutory * (1 - claimed_u[unit])
    duty = value * paid * rng.lognormal(0, 0.05, size=unit.size)
    # Population truth. Scale, rate and claimed share are drawn apart, so the value weighted gap
    # has the expected value of the product: mean rate, times mean claimed share of Beta(2, 5),
    # times the mean of the small noise on duty.
    rate_mean, claimed_mean, noise_mean = 0.085, 2 / 7, float(np.exp(0.05**2 / 2))
    truth = -rate_mean * claimed_mean * noise_mean
    return Rates(unit=unit, value=value, duty=duty, statutory=statutory, truth=truth)


@dataclass(frozen=True)
class Panel:
    y: Array
    event: Array
    truth: dict[int, float]


def panel(
    rng: np.random.Generator,
    treated: int = 60,
    comparison: int = 120,
    months: int = MONTHS,
    pre_trend: float = 0.0,
) -> Panel:
    """Log quantity with unit and month effects. Treated units move ahead of a dated change: up 0.08
    two months before and 0.15 one month before, then down 0.20 from the change on. A planted pre
    trend adds a straight line over the six months before."""
    truth = {k: 0.0 for k in range(-6, 7)}
    truth.update({-2: 0.08, -1: 0.15})
    truth.update({k: -0.20 for k in range(0, 7)})
    if pre_trend:
        for k in range(-6, 0):
            truth[k] += pre_trend * (k + 7)
    units = treated + comparison
    event = np.full(units, np.nan)
    event[:treated] = rng.integers(12, months - 8, size=treated)
    y = rng.normal(0, 1, size=(units, 1)) + np.cumsum(rng.normal(0, 0.05, size=months))[None, :]
    rel = np.arange(months)[None, :] - event[:, None]
    for k, b in truth.items():
        hit = (rel >= k) if k == 6 else (rel == k)
        y = y + b * np.where(np.isnan(rel), False, hit)
    y = y + rng.normal(0, 0.3, size=y.shape)
    if pre_trend:
        # The line keeps going back to the start of the panel, so the reference is not flat.
        early = np.where(np.isnan(rel), False, rel < -6)
        y = y + pre_trend * np.where(early, rel + 7, 0.0)
    return Panel(y=y, event=event, truth=truth)


@dataclass(frozen=True)
class Shares:
    before: Array
    after: Array
    origin: int
    change: float
    within: float
    between: float


def _family(rng: np.random.Generator, lines: int, origins: int) -> tuple[Array, Array]:
    """Origin zero loses up to ten points of share inside every line, and lines where it is strong
    shrink in the family, so both parts are negative."""
    base = rng.dirichlet(np.ones(origins) * 2, size=lines)
    later = base.copy()
    moved = np.minimum(0.10, later[:, 0])
    later[:, 0] -= moved
    later[:, 1:] += (moved / (origins - 1))[:, None]
    size0 = rng.lognormal(10, 1, size=lines)
    size1 = size0 * np.exp(-1.5 * (base[:, 0] - 1 / origins))
    before = size0[:, None] * base * rng.lognormal(0, 0.15, size=base.shape)
    after = size1[:, None] * later * rng.lognormal(0, 0.15, size=later.shape)
    return before, after


def share_truth(origins: int = 5, lines: int = 400_000, seed: int = 0) -> tuple[float, float, float]:
    """The population parts, from one very large family drawn the same way. Every part is a ratio of
    sums over lines, so it settles as the number of lines grows."""
    from tenthdigit_study.estimators import shift_share

    before, after = _family(np.random.default_rng(seed), lines, origins)
    return shift_share(before, after, 0)


def shares(
    rng: np.random.Generator, truth: tuple[float, float, float], lines: int = 150, origins: int = 5
) -> Shares:
    before, after = _family(rng, lines, origins)
    change, within, between = truth
    return Shares(before, after, 0, change, within, between)
