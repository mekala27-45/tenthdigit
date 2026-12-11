"""Prove each study estimator on simulated data with a known answer, against the plan's criteria.

python scripts/study_simulate.py [--check] [--replications N] [--draws-scale F]

Every number here is simulated. For each estimator the script draws a number of data sets from the
study simulator, runs the estimator with its interval, and scores the mean estimate, the interval
coverage, the placebo and the pre trend test against docs/study/plan.md. The seed is fixed, so a run
gives the same results on any machine up to rounding.

The script first checks that the plan still has the digest it was registered with, or the digest a
dated deviation names. An estimator that fails a criterion is reported as failed and the run exits
non zero, since the plan says such an estimator does not touch real data.

With --check, the run is repeated and compared with results/study/simulator.json; nothing is written.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tenthdigit_core.manifest import ManifestBuilder
from tenthdigit_study import estimators as est
from tenthdigit_study import plan, simulate

PLAN = ROOT / "docs" / "study" / "plan.md"
RECORD = ROOT / "results" / "study" / "plan.json"
LOG = ROOT / "docs" / "study" / "deviations.md"
OUT = ROOT / "results" / "study" / "simulator.json"
PART = ROOT / "results" / "parts" / "study_simulator.json"

SEED = 20261211
REPLICATIONS = 100
DRAWS = {"gap": 1000, "event": 500}
SIZES = (35, 60, 150)
PRE_TREND = 0.04
PLACEBO_AT = -1

BIAS = 0.10
ABSOLUTE = 0.01
COVER_LOW, COVER_HIGH = 0.88, 0.99
PLACEBO_MAX = 0.10
SIZE_MAX, POWER_MIN = 0.10, 0.80
ROUND = 4


def bias_ok(mean: float, truth: float, share: bool) -> bool:
    """Within ten percent of the truth, or within 0.01 where the truth is a share or is zero."""
    if share or truth == 0.0:
        return abs(mean - truth) <= ABSOLUTE
    return abs(mean - truth) <= BIAS * abs(truth)


def cover_ok(rate: float) -> bool:
    return COVER_LOW <= rate <= COVER_HIGH


def scored(
    name: str, truth: float, values: list[float], hits: int, n: int, share: bool = False
) -> dict[str, Any]:
    mean = float(np.mean(values))
    rate = hits / n
    return {
        "name": name,
        "truth": round(truth, ROUND),
        "mean": round(mean, ROUND),
        "coverage": round(rate, ROUND),
        "bias_ok": bias_ok(mean, truth, share),
        "cover_ok": cover_ok(rate),
    }


def question_one(rng: np.random.Generator, n: int, draws: int) -> dict[str, Any]:
    values, hits, truth = [], 0, 0.0
    for _ in range(n):
        data = simulate.rates(rng)
        truth = data.truth
        e = est.gap(data.unit, data.value, data.duty, data.statutory, rng, draws)
        values.append(e.value)
        hits += e.holds(truth)
    row = scored("gap", truth, values, hits, n)
    return {"rows": [row], "passes": row["bias_ok"] and row["cover_ok"]}


def question_two(rng: np.random.Generator, n: int, draws: int) -> dict[str, Any]:
    times = est.event_times()
    values: dict[int, list[float]] = {k: [] for k in times}
    hits = dict.fromkeys(times, 0)
    truth: dict[int, float] = {}
    size = power = placebo = 0
    for _ in range(n):
        data = simulate.panel(rng)
        truth = data.truth
        study = est.event_study(data.y, data.event, rng, draws)
        for k in times:
            values[k].append(study.at(k).value)
            hits[k] += study.at(k).holds(truth[k])
        size += study.pre_trend_p < 0.05
        y, moved = est.placebo(data.y, data.event)
        placebo += est.event_study(y, moved, rng, draws).at(PLACEBO_AT).excludes_zero
        trended = simulate.panel(rng, pre_trend=PRE_TREND)
        power += est.event_study(trended.y, trended.event, rng, draws).pre_trend_p < 0.05
    rows = [scored(f"event time {k}", truth[k], values[k], hits[k], n) for k in times]
    checks = {
        "placebo_excludes_zero": round(placebo / n, ROUND),
        "pre_trend_rejects_without": round(size / n, ROUND),
        "pre_trend_rejects_planted": round(power / n, ROUND),
    }
    passes = (
        all(r["bias_ok"] and r["cover_ok"] for r in rows)
        and checks["placebo_excludes_zero"] <= PLACEBO_MAX
        and checks["pre_trend_rejects_without"] <= SIZE_MAX
        and checks["pre_trend_rejects_planted"] >= POWER_MIN
    )
    return {"rows": rows, **checks, "passes": passes}


def question_three(rng: np.random.Generator, n: int) -> dict[str, Any]:
    truth = simulate.share_truth()
    names = ("change", "within", "between")
    sizes = []
    for lines in SIZES:
        values: list[list[float]] = [[], [], []]
        hits = [0, 0, 0]
        for _ in range(n):
            data = simulate.shares(rng, truth, lines=lines)
            for i, e in enumerate(est.origin_shift(data.before, data.after, data.origin)):
                values[i].append(e.value)
                hits[i] += e.holds(truth[i])
        rows = [scored(f"{names[i]}, {lines} lines", truth[i], values[i], hits[i], n, True) for i in range(3)]
        sizes.append({"lines": lines, "rows": rows})
    rows = [r for size in sizes for r in size["rows"]]
    held = [r for r in rows if not r["name"].startswith("between")]
    between = [size["lines"] for size in sizes if size["rows"][2]["cover_ok"]]
    return {
        "rows": rows,
        "between_interval_from": min(between) if between else None,
        "passes": all(r["bias_ok"] for r in rows) and all(r["cover_ok"] for r in held),
    }


def run(replications: int, scale: float) -> dict[str, Any]:
    digest = plan.check(PLAN, RECORD, LOG)
    rng = np.random.default_rng(SEED)
    draws = {k: max(20, int(v * scale)) for k, v in DRAWS.items()}
    out = {
        "plan_sha256": digest,
        "registered": plan.registered(RECORD)["registered"],
        "seed": SEED,
        "replications": replications,
        "draws": draws,
        "pre_trend_planted": PRE_TREND,
        "placebo_read_at": PLACEBO_AT,
        "simulated": True,
        "gap": question_one(rng, replications, draws["gap"]),
        "timing": question_two(rng, replications, draws["event"]),
        "origin_shift": question_three(rng, replications),
    }
    out["passes"] = all(out[q]["passes"] for q in ("gap", "timing", "origin_shift"))
    return out


def manifest(result: dict[str, Any]) -> Any:
    b = ManifestBuilder(result["registered"])
    common = {
        "origin": "scripts/study_simulate.py",
        "population": f"{result['replications']} simulated data sets for each study estimator",
        "source": "simulated",
    }
    b.value("study.sim_replications", result["replications"], "int", **common)
    b.value("study.sim_passes", "passes" if result["passes"] else "fails", "text", **common)
    b.value("study.sim_gap_coverage", result["gap"]["rows"][0]["coverage"], "pct0", **common)
    timing = result["timing"]
    b.value("study.sim_placebo", timing["placebo_excludes_zero"], "pct0", **common)
    b.value("study.sim_pretrend_size", timing["pre_trend_rejects_without"], "pct0", **common)
    b.value("study.sim_pretrend_power", timing["pre_trend_rejects_planted"], "pct0", **common)
    smallest = result["origin_shift"]["between_interval_from"]
    b.value("study.sim_between_from", smallest, "int", **common)
    rows = [
        [q, r["name"], r["truth"], r["mean"], r["coverage"]]
        for q in ("gap", "timing", "origin_shift")
        for r in result[q]["rows"]
    ]
    b.table(
        "study.sim_by_estimate",
        ["question", "estimate", "truth", "mean", "coverage"],
        ["text", "text", "float3", "float3", "pct0"],
        rows,
        **common,
    )
    return b.build()


def same(a: Any, b: Any) -> bool:
    """Equal up to the last rounded digit, so a different linear algebra library cannot fail it."""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b, strict=True))
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) <= 2 * 10**-ROUND
    return bool(a == b)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--replications", type=int, default=REPLICATIONS)
    parser.add_argument("--draws-scale", type=float, default=1.0)
    args = parser.parse_args()
    full = args.replications == REPLICATIONS and args.draws_scale == 1.0
    if not full and not args.check:
        raise SystemExit("a smaller run is for trying the code; only the full run writes the results")
    result = run(args.replications, args.draws_scale)
    if args.check:
        if full and not same(result, json.loads(OUT.read_text(encoding="utf-8"))):
            print("the study simulator differs from the stored results")
            return 1
        print(
            f"study simulator: {'passes' if result['passes'] else 'fails'} on {args.replications} data sets"
        )
        return 0 if result["passes"] or not full else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    PART.write_text(manifest(result).model_dump_json(indent=1) + "\n", encoding="utf-8")
    print(f"study simulator: {'passes' if result['passes'] else 'fails'}")
    return 0 if result["passes"] else 1


if __name__ == "__main__":
    sys.exit(main())
