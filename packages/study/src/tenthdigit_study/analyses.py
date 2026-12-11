"""The three questions of the plan, run on the mart. Each returns plain data for the results file,
in the neutral words the plan asks for: a figure, its interval, and the plan's reading of it.

The rules for when a figure is reported with an interval come from the stored simulator run, never
from a number written here.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from tenthdigit_study import estimators as est
from tenthdigit_study.marts import (
    Cell,
    FamilyShares,
    GapInput,
    PanelInput,
    Rated,
    gap_input,
    panel_input,
    share_input,
)

GAP_DRAWS = 1000
EVENT_DRAWS = 500
PRE_TREND_ALPHA = 0.05
ROUND = 4


def figure(e: est.Estimate) -> dict[str, float]:
    return {"value": round(e.value, ROUND), "low": round(e.low, ROUND), "high": round(e.high, ROUND)}


def quarter(month: str) -> str:
    year, m = month.split("-")
    return f"{year} Q{(int(m) - 1) // 3 + 1}"


# Question one


def _gap(data: GapInput, keep: np.ndarray, rng: np.random.Generator) -> dict[str, Any]:
    e = est.gap(data.unit[keep], data.value[keep], data.duty[keep], data.statutory[keep], rng, GAP_DRAWS)
    reading = "a measured gap" if e.excludes_zero else "no measured gap"
    return {
        **figure(e),
        "cells": int(keep.sum()),
        "units": len(set(data.unit[keep].tolist())),
        "reading": reading,
    }


def question_one(data: GapInput, check: GapInput, rng: np.random.Generator) -> dict[str, Any]:
    """The value weighted gap overall, by family and by quarter, and the same overall figure with
    consumption value as the weight."""
    every = np.ones(data.unit.size, dtype=bool)
    families = np.array(data.families)
    quarters = np.array([quarter(m) for m in data.months])
    return {
        "overall": _gap(data, every, rng),
        "by_family": {f: _gap(data, families == f, rng) for f in sorted(set(data.families))},
        "by_quarter": {q: _gap(data, quarters == q, rng) for q in sorted(set(quarters.tolist()))},
        "check_consumption_weight": _gap(check, np.ones(check.unit.size, dtype=bool), rng),
        "dropped": dict(data.dropped),
    }


# Question two


def question_two(data: PanelInput, rng: np.random.Generator) -> dict[str, Any]:
    """The event study, its pre trend test and its placebo. No treated unit means no estimate, and
    the result says so rather than giving a figure."""
    treated = int(np.sum(~np.isnan(data.event)))
    base = {
        "units": len(data.units),
        "treated": treated,
        "months": list(data.months),
        "dropped": dict(data.dropped),
    }
    if treated == 0 or treated == len(data.units):
        return {**base, "reading": "no estimate: the panel needs both treated and comparison units"}
    study = est.event_study(data.y, data.event, rng, EVENT_DRAWS)
    leads = {k: study.at(k) for k in est.ANTICIPATION}
    y, moved = est.placebo(data.y, data.event)
    placebo_treated = int(np.sum(~np.isnan(moved)))
    if 0 < placebo_treated < len(moved):
        p = est.event_study(y, moved, rng, EVENT_DRAWS).at(-1)
        placebo: dict[str, Any] = {**figure(p), "treated": placebo_treated, "excludes_zero": p.excludes_zero}
    else:
        placebo = {
            "treated": placebo_treated,
            "reading": "no placebo: no treated unit keeps six months before",
        }
    return {
        **base,
        "event_times": {str(k): figure(e) for k, e in zip(study.times, study.estimates, strict=True)},
        "pre_trend_p": round(study.pre_trend_p, ROUND),
        "pre_trend_fails": study.pre_trend_p < PRE_TREND_ALPHA,
        "placebo": placebo,
        "reading": (
            "movement ahead of the change"
            if any(e.excludes_zero for e in leads.values())
            else "no measured movement ahead of the change"
        ),
    }


# Question three


def interval_sizes(simulator: dict[str, Any]) -> dict[str, int]:
    """For each part, the smallest family size at which the stored simulator run shows its interval
    covering as the plan asks. A part never shown to cover gets no interval at any size."""
    out: dict[str, int] = {}
    for row in simulator["origin_shift"]["rows"]:
        part, size = row["name"].split(", ")
        lines = int(size.split()[0])
        if row["cover_ok"]:
            out[part] = min(out.get(part, lines), lines)
    return out


def no_interval(part: str, sizes: dict[str, int]) -> str:
    if part not in sizes:
        return "no interval: the simulator never shows it covering as the plan asks"
    return f"no interval: the simulator shows it covering as the plan asks from {sizes[part]} lines"


def question_three(families: list[FamilyShares], simulator: dict[str, Any]) -> dict[str, Any]:
    sizes = interval_sizes(simulator)
    out: dict[str, Any] = {}
    for f in families:
        n = len(f.lines)
        rows = []
        if n < 2:
            out[f.family] = {"lines": n, "reading": "no estimate: the family has fewer than two lines"}
            continue
        for j, origin in enumerate(f.origins):
            if f.before[:, j].sum() == 0 and f.after[:, j].sum() == 0:
                continue
            parts = dict(
                zip(("change", "within", "between"), est.origin_shift(f.before, f.after, j), strict=True)
            )
            row: dict[str, Any] = {"origin": origin}
            for name, e in parts.items():
                if n >= sizes.get(name, n + 1):
                    row[name] = figure(e)
                else:
                    row[name] = {"value": round(e.value, ROUND), "reason": no_interval(name, sizes)}
            if "low" not in row["within"]:
                row["reading"] = "no reading: the within part has no interval at this size"
            elif parts["within"].excludes_zero:
                row["reading"] = "a measured shift inside lines"
            else:
                row["reading"] = "no measured shift inside lines"
            rows.append(row)
        out[f.family] = {"lines": n, "origins": rows}
    return out


# One generator per question, so a notebook that runs one question gives the figure the script gave.

SEED = 20261211


def generator(question: int, seed: int = SEED) -> np.random.Generator:
    return np.random.default_rng([seed, question])


def one(cells: list[Cell], rated: Rated, seed: int = SEED) -> dict[str, Any]:
    return question_one(
        gap_input(cells, rated), gap_input(cells, rated, weight="consumption"), generator(1, seed)
    )


def two(cells: list[Cell], rated: Rated, seed: int = SEED) -> dict[str, Any]:
    return question_two(panel_input(cells, rated), generator(2, seed))


def three(cells: list[Cell], simulator: dict[str, Any]) -> dict[str, Any]:
    return question_three(share_input(cells), simulator)
