"""Track B: HSCodeComp as a transfer test. Never trained on.

Runs the leakage check, the label audit against the schedule in force on the as of date, and every
baseline that needs no training data (schedule search), scored at four and six digits with bootstrap
intervals. Writes results/bench/track_b.json and a manifest part. The baselines that need Track A
train run in run_track_a.py once ATLAS is fetched.

python scripts/run_track_b.py [--as-of 2026-12-08]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tenthdigit_bench import leakage, metrics
from tenthdigit_bench.audit import audit
from tenthdigit_core.manifest import ManifestBuilder
from tenthdigit_models.baselines import ScheduleSearch
from tenthdigit_precedents.adapters import hscodecomp
from tenthdigit_schedule.store import Store

DATA = ROOT / "data" / "raw" / "datasets" / "hscodecomp__data__test_data.jsonl"
STORE = ROOT / "data" / "stores" / "schedule"
LEVELS = (2, 4, 6)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", default=date.today().isoformat())
    args = parser.parse_args()
    as_of = date.fromisoformat(args.as_of)
    rows = [json.loads(line) for line in DATA.read_text(encoding="utf-8").splitlines() if line.strip()]
    track = hscodecomp(rows)
    named = [p.row_id for p in track if leakage.names_own_code(p)]
    track = [leakage.strip_own_code(p) for p in track]
    store = Store(STORE)
    label_audit = audit(track, store, as_of)
    search = ScheduleSearch(store, as_of)
    started = time.perf_counter()
    predictions = [metrics.Prediction(p.row_id, p.code, tuple(search.rank(p.description, 5))) for p in track]
    elapsed_ms = (time.perf_counter() - started) * 1000 / len(track)
    scores = metrics.score(predictions)
    valid = [p for p in predictions if p.truth in label_audit.valid_codes]
    scores_valid = metrics.score(valid) if valid else {}
    result = {
        "track": "B",
        "dataset": "HSCodeComp",
        "as_of": as_of.isoformat(),
        "rows": len(track),
        "inputs_naming_their_own_code": len(named),
        "label_audit": {
            "labels": label_audit.labels,
            "in_store_since_2024": label_audit.in_store,
            "valid_on_as_of": label_audit.valid_on_date,
            "never_since_2024": label_audit.never_since_2024,
        },
        "schedule_search": {
            "leaf_lines_indexed": len(search.codes),
            "median_ms_per_item": round(elapsed_ms, 2),
            "all_labels": {
                k: vars(v) for k, v in scores.items() if k.startswith(("exact_2", "exact_4", "exact_6"))
            },
            "labels_valid_on_as_of": {
                k: vars(v) for k, v in scores_valid.items() if k.startswith(("exact_2", "exact_4", "exact_6"))
            },
            "heading_top5": vars(scores["heading_top5"]),
        },
        "workflow_run": os.environ.get("GITHUB_RUN_ID"),
    }
    out = ROOT / "results" / "bench" / "track_b.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")

    b = ManifestBuilder(as_of.isoformat())
    common = {"origin": "scripts/run_track_b.py", "source": "hscodecomp"}
    b.value("trackb.rows", len(track), "int", population="HSCodeComp products", **common)
    b.value("trackb.named_own_code", len(named), "int", population="HSCodeComp products", **common)
    b.value(
        "trackb.labels_valid",
        label_audit.valid_on_date,
        "int",
        population="distinct HSCodeComp labels",
        **common,
    )
    b.value("trackb.labels", label_audit.labels, "int", population="distinct HSCodeComp labels", **common)
    for level in (4, 6):
        e = scores[f"exact_{level}"]
        for part, value in (("value", e.value), ("low", e.low), ("high", e.high)):
            b.value(
                f"trackb.search.exact{level}.{part}",
                value,
                "pct1",
                population="HSCodeComp products, all labels",
                **common,
            )
    b.value(
        "published.hscodecomp.best_system",
        0.468,
        "pct1",
        origin="docs/SPEC.md section 7",
        population="HSCodeComp, best system as published, not rerun",
        source="published",
    )
    b.value(
        "published.hscodecomp.experts",
        0.95,
        "pct1",
        origin="docs/SPEC.md section 7",
        population="HSCodeComp, human experts as published, not rerun",
        source="published",
    )
    part = ROOT / "results" / "parts" / "track_b.json"
    part.parent.mkdir(parents=True, exist_ok=True)
    part.write_text(b.build().model_dump_json(indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
