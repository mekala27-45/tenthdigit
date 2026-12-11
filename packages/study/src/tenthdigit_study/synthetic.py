"""A synthetic study mart with a planted answer, for the tests and for the notebooks when no mart
of trade statistics is on disk.

Every cell here is synthetic. No line, origin, value, quantity or rate is a trade statistic, and a
figure computed from this mart is labeled synthetic wherever it is shown.

Two families of forty lines, two origins each, from January 2023 to December 2025. Statutory rates
start in January 2024, as in the stored schedule. Half the lines move from 10 to 20 percent in July
2025 and their log quantity drops by 0.3 from then on; the rest stay at 10 percent. Every cell pays
80 percent of its statutory rate. The first origin's value falls by 30 percent inside every line in
the last twelve months.
"""

from __future__ import annotations

from datetime import date

import numpy as np

from tenthdigit_study.marts import Cell, Rated, statutory

LABEL = "synthetic"
MONTHS = tuple(f"{y}-{m:02d}" for y in (2023, 2024, 2025) for m in range(1, 13))
RATES_FROM = date(2024, 1, 1)
CHANGE = "2025-07"
DROP = 0.3
PAID = 0.8
SHRINK = 0.7
FAMILIES = ("glass", "tableware")
LINES = 40
ORIGINS = ("ORIGIN A", "ORIGIN B")


def mart(seed: int = 0) -> tuple[list[Cell], Rated]:
    rng = np.random.default_rng(seed)
    cells, rates = [], {}
    for f, family in enumerate(FAMILIES):
        for k in range(LINES):
            line = f"{6911 + f}{k:06d}"
            treated = k % 2 == 0
            for o, origin in enumerate(ORIGINS):
                level = rng.normal(5, 1)
                for t, m in enumerate(MONTHS):
                    after = treated and m >= CHANGE
                    level_rate = 0.20 if after else 0.10
                    rates[f"{line} {origin} {m}"] = level_rate
                    log_q = level + 0.01 * t - (DROP if after else 0.0) + rng.normal(0, 0.05)
                    value = 1000.0 * (1 + k % 3) * (SHRINK if o == 0 and m >= "2025-01" else 1.0)
                    value *= float(np.exp(rng.normal(0, 0.05)))
                    cells.append(
                        Cell(
                            line=line,
                            family=family,
                            origin=origin,
                            month=m,
                            general=value,
                            consumption=value,
                            dutiable=value,
                            duty=PAID * level_rate * value,
                            quantity=float(np.exp(log_q)),
                            unit="NO",
                        )
                    )

    def rate(
        line: str, origin: str, day: date, value: float, q: float, unit: str
    ) -> tuple[float | None, int]:
        del value, q, unit
        return rates[f"{line} {origin} {day:%Y-%m}"], 0

    return cells, statutory(cells, rate, RATES_FROM)


def planted_gap(cells: list[Cell], rated: Rated) -> float:
    """The gap the mart was built with: every cell pays PAID of its rate, so the gap is minus the rest
    of the value weighted rate over the cells with a rate."""
    keep = np.isfinite(rated.statutory)
    value = np.array([c.dutiable for c in cells])[keep]
    return -(1 - PAID) * float(np.sum(value * rated.statutory[keep]) / value.sum())
