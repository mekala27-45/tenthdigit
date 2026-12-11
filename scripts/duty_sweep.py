"""Run the duty engine over every tariff line of the six goods families on the real store.

For each line in force on the as of date, for a few origins and entry dates, the engine returns the
base duty and the measures, applied, open or not applied. The sweep counts what it could and could
not price, and why. It is a check that the engine reads the whole schedule the families rely on,
not a price list: the value is a fixed 1000.00 and no quantity is given, so a specific rate has no
figure by design.

python scripts/duty_sweep.py [--as-of 2026-12-08]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tenthdigit_core.manifest import ManifestBuilder
from tenthdigit_duty import DutyRequest, assess, scope
from tenthdigit_schedule.store import Store
from tenthdigit_skills.catalog import Catalog

STORE = ROOT / "data" / "stores" / "schedule"
OUT = ROOT / "results" / "duty" / "sweep.json"
PART = ROOT / "results" / "parts" / "duty_sweep.json"
SCOPE = ROOT / "rules" / "scope"
ORIGINS = ("China", "Vietnam", "India", "Mexico", "Canada", "Italy")
DATES = (date(2025, 3, 15), date(2025, 10, 1), date(2026, 6, 1))
VALUE = Decimal("1000.00")


def headings() -> list[str]:
    catalog = Catalog(ROOT / "skills", ROOT / "results" / "skills" / "evals.json")
    return sorted({h for s in catalog.skills.values() if s.meta.kind == "family" for h in s.meta.headings})


def reason_key(status: str, reason: str) -> str:
    key = re.sub(r"\d{4}(?:\.\d{2}){1,3}", "a line", reason.split(",")[0])
    key = re.sub(r"U\.S\. note \S+", "a note", key)
    key = re.sub(r"\d{4}HTS\w*", "the release", key)
    key = re.sub(r"\d{4}-\d{2}-\d{2}", "a date", key)
    return f"{status}: {key}" if key else status


def sweep(store: Store, codes: list[str], as_of: date, book: scope.Book) -> dict[str, Any]:
    status: Counter[str] = Counter()
    reasons: Counter[str] = Counter()
    base_kinds: Counter[str] = Counter()
    priced = with_measure = footnoted = by_rule = runs = 0
    started = time.perf_counter()
    for day in (*DATES, as_of):
        for code in codes:
            if store.line_as_of(code, day) is None:
                continue
            for origin in ORIGINS:
                duty = assess(store, DutyRequest(code=code, origin=origin, entry_date=day, value=VALUE), book)
                runs += 1
                base_kinds[duty.base.kind] += 1
                priced += duty.total is not None
                with_measure += bool(duty.applied())
                for m in duty.measures:
                    status[m.status] += 1
                    footnoted += m.status == "applied" and "footnote" in m.reason
                    by_rule += m.status == "applied" and book.release in m.reason
                    reasons[reason_key(m.status, m.reason)] += 1
    seconds = time.perf_counter() - started
    return {
        "runs": runs,
        "priced": priced,
        "runs_with_an_applied_measure": with_measure,
        "measures": dict(status),
        "applied_by_footnote": footnoted,
        "applied_by_scope_rule": by_rule,
        "base_kinds": dict(base_kinds),
        "reasons": dict(reasons.most_common()),
        "ms_per_run": round(1000 * seconds / max(runs, 1), 1),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", default="2026-12-08")
    args = parser.parse_args()
    as_of = date.fromisoformat(args.as_of)
    store = Store(STORE)
    book = scope.load(SCOPE / "country_measures.yaml", SCOPE / "sources.json")
    codes = sorted({r["code"] for h in headings() for r in store.children(h, as_of) if len(r["code"]) == 10})
    result = {
        "as_of": as_of.isoformat(),
        "headings": headings(),
        "lines": len(codes),
        "origins": list(ORIGINS),
        "entry_dates": [d.isoformat() for d in (*DATES, as_of)],
        "value": str(VALUE),
        "note": "no quantity is given, so a specific or compound rate has no figure by design",
        "scope_rules": book.release,
        **sweep(store, codes, as_of, book),
        "workflow_run": os.environ.get("GITHUB_RUN_ID"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    b = ManifestBuilder(result["as_of"])
    common = {"origin": "scripts/duty_sweep.py", "source": "schedule"}
    population = "tariff lines of the six goods families, six origins, four entry dates"
    for key in (
        "lines",
        "runs",
        "priced",
        "runs_with_an_applied_measure",
        "applied_by_footnote",
        "applied_by_scope_rule",
    ):
        b.value(f"duty.sweep.{key}", result[key], "int", population=population, **common)
    for s in ("applied", "depends", "not applied"):
        b.value(
            f"duty.sweep.{s.replace(' ', '_')}",
            result["measures"].get(s, 0),
            "int",
            population=population,
            **common,
        )
    PART.parent.mkdir(parents=True, exist_ok=True)
    PART.write_text(b.build().model_dump_json(indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k not in ("headings",)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
