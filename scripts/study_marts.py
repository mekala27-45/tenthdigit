"""Build the study mart from the stored Census tables: every cell with its statutory rate.

python scripts/pull_release.py census
python scripts/pull_release.py store
python scripts/study_marts.py

Reads data/raw/census and the schedule store, writes data/study/marts/cells.parquet and
results/study/marts.json with every count of what was dropped and why. The engine is called once
per cell, so a full run takes a while; it prints its progress.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tenthdigit_schedule.store import Store
from tenthdigit_study import marts

RAW = ROOT / "data" / "raw" / "census"
STORE = ROOT / "data" / "stores" / "schedule"
LINES = ROOT / "data" / "study" / "lines.json"
MART = ROOT / "data" / "study" / "marts" / "cells.parquet"
OUT = ROOT / "results" / "study" / "marts.json"


def main() -> int:
    if not RAW.exists() or not any(RAW.glob("census-*.json")):
        raise SystemExit("no Census tables in data/raw/census; run the census fetch, then pull it")
    family_of = marts.families(LINES)
    found = marts.traded(marts.read(RAW, family_of))
    store = Store(STORE)
    first = min(r["valid_from"] for r in store.releases())
    print(f"{len(found.cells)} cells; statutory rates from {first}")
    rated = marts.statutory(found.cells, marts.engine(store), first)
    marts.save(found.cells, rated, MART)
    gap = marts.gap_input(found.cells, rated)
    panel = marts.panel_input(found.cells, rated)
    shares = marts.share_input(found.cells)
    dropped: Counter[str] = Counter(found.dropped) + rated.dropped
    body = {
        "cells": len(found.cells),
        "lines": len({c.line for c in found.cells}),
        "origins": len({c.origin for c in found.cells}),
        "months": sorted({c.month for c in found.cells}),
        "statutory_from": first.isoformat(),
        "cells_with_open_measures": int((rated.open_measures > 0).sum()),
        "dropped": dict(sorted(dropped.items())),
        "gap": {
            "cells": int(gap.unit.size),
            "units": len(set(gap.unit.tolist())),
            "dropped": dict(gap.dropped),
        },
        "panel": {
            "units": len(panel.units),
            "treated": int((panel.event == panel.event).sum()),
            "months": len(panel.months),
            "dropped": dict(panel.dropped),
        },
        "shares": [{"family": f.family, "lines": len(f.lines), "origins": len(f.origins)} for f in shares],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(body, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in body.items() if k != "months"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
