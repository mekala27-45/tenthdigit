"""Write the ten digit lines of the six goods families that the study fetches from Census.

python scripts/study_lines.py

A line is listed when the schedule store has it under a family heading on the first day of any month
from January 2023 to the month the list is written. The store holds releases from 2024, so earlier
months add nothing; a line that ended before 2024 is not in the list.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tenthdigit_schedule.store import Store

from scripts.simulate import families

STORE = ROOT / "data" / "stores" / "schedule"
OUT = ROOT / "data" / "study" / "lines.json"
START = date(2023, 1, 1)
END = date(2026, 12, 1)


def months() -> list[date]:
    out, day = [], START
    while day <= END:
        out.append(day)
        day = date(day.year + day.month // 12, day.month % 12 + 1, 1)
    return out


def main() -> int:
    store = Store(STORE)
    found: dict[str, list[str]] = {}
    for family, headings in sorted(families().items()):
        codes = {
            str(r["code"])
            for day in months()
            for h in headings
            for r in store.children(h, day)
            if len(str(r["code"])) == 10
        }
        found[family] = sorted(codes)
    body = {"from": START.isoformat(), "to": END.isoformat(), "families": found}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(body, indent=1) + "\n", encoding="utf-8")
    print(f"{sum(len(v) for v in found.values())} lines over {len(found)} families")
    return 0


if __name__ == "__main__":
    sys.exit(main())
