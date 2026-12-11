"""Run the three questions of the registered plan on the study mart.

python scripts/study_marts.py
python scripts/study_analyze.py

It refuses to run when the plan does not match its record or its last dated deviation, or when the
stored simulator run did not pass, since the plan says an estimator that fails does not touch real
data. Writes results/study/analyses.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

import numpy as np
from tenthdigit_study import analyses, marts, plan

PLAN = ROOT / "docs" / "study" / "plan.md"
RECORD = ROOT / "results" / "study" / "plan.json"
LOG = ROOT / "docs" / "study" / "deviations.md"
SIMULATOR = ROOT / "results" / "study" / "simulator.json"
MART = ROOT / "data" / "study" / "marts" / "cells.parquet"
OUT = ROOT / "results" / "study" / "analyses.json"
SEED = 20261211


def main() -> int:
    digest = plan.check(PLAN, RECORD, LOG)
    simulator = json.loads(SIMULATOR.read_text(encoding="utf-8"))
    if not simulator.get("passes") or simulator.get("plan_sha256") != plan.registered(RECORD)["sha256"]:
        raise SystemExit("the stored simulator run did not pass on the registered plan; no data is read")
    if not MART.exists():
        raise SystemExit("no study mart; run scripts/study_marts.py first")
    cells, rated = marts.load(MART)
    rng = np.random.default_rng(SEED)
    body = {
        "plan_sha256": digest,
        "deviations": [d for d, _ in plan.deviations(LOG)],
        "seed": SEED,
        "source": "census",
        "question_one": analyses.question_one(
            marts.gap_input(cells, rated), marts.gap_input(cells, rated, weight="consumption"), rng
        ),
        "question_two": analyses.question_two(marts.panel_input(cells, rated), rng),
        "question_three": analyses.question_three(marts.share_input(cells), simulator),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(body, indent=1) + "\n", encoding="utf-8")
    print(f"question one: {body['question_one']['overall']}")
    print(f"question two: {body['question_two']['reading']}")
    print(f"question three: {len(body['question_three'])} families")
    return 0


if __name__ == "__main__":
    sys.exit(main())
