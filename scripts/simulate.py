"""Build the simulated importer from one seed and write it to data/sim/.

Needs the schedule store, because every rate comes from the duty engine on the stored schedule as of
the entry date. With --check it builds again and fails when the committed files differ, so the
simulated data on the site is always what this seed and this code produce.

python scripts/simulate.py [--seed 45] [--as-of 2026-12-08] [--check]
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from pydantic import BaseModel
from tenthdigit_core.manifest import ManifestBuilder
from tenthdigit_duty import scope
from tenthdigit_schedule.store import Store
from tenthdigit_sim import IMPORTER, world
from tenthdigit_sim.build import Settings, catalog, entries, events
from tenthdigit_sim.planted import planted
from tenthdigit_skills.catalog import Catalog

STORE = ROOT / "data" / "stores" / "schedule"
OUT = ROOT / "data" / "sim"
PART = ROOT / "results" / "parts" / "sim.json"
SCOPE = ROOT / "rules" / "scope"


def families() -> dict[str, list[str]]:
    skills = Catalog(ROOT / "skills", ROOT / "results" / "skills" / "evals.json").skills
    return {s.name: list(s.meta.headings) for s in skills.values() if s.meta.kind == "family"}


def lines(records: list[Any]) -> str:
    return "".join(r.model_dump_json() + "\n" for r in records)


def render(s: Settings) -> dict[str, str]:
    store = Store(STORE)
    book = scope.load(SCOPE / "country_measures.yaml", SCOPE / "sources.json")
    rng = random.Random(s.seed)
    products = catalog(store, families(), s, rng)
    book_entries = entries(store, book, products, s, rng)
    book_events = events(book_entries, s, rng)
    cases = planted(store, book, products, rng)
    kinds = Counter(e.kind for e in book_events)
    summary = {
        "importer": IMPORTER,
        "simulated": True,
        "seed": s.seed,
        "as_of": s.as_of.isoformat(),
        "catalog": "provisional: drawn from schedule lines of the six families, not from Track A",
        "products": len(products),
        "products_by_family": dict(sorted(Counter(p.family for p in products).items())),
        "products_by_origin": dict(sorted(Counter(p.origin for p in products).items())),
        "entries": len(book_entries),
        "entry_lines": sum(len(e.lines) for e in book_entries),
        "entries_by_type": dict(sorted(Counter(e.type for e in book_entries).items())),
        "first_entry": min(e.entry_date for e in book_entries).isoformat(),
        "last_entry": max(e.entry_date for e in book_entries).isoformat(),
        "entries_with_ieepa_duty": sum(world.ieepa_paid(e) > 0 for e in book_entries),
        "value": str(sum((ln.value for e in book_entries for ln in e.lines), Decimal("0"))),
        "deposited": str(sum((e.deposited() for e in book_entries), Decimal("0"))),
        "ieepa_deposited": str(sum((world.ieepa_paid(e) for e in book_entries), Decimal("0"))),
        "events": dict(sorted(kinds.items())),
        "planted": len(cases),
        "planted_by_outcome": dict(sorted(Counter(p.outcome for p in cases).items())),
        "interest": "simple interest at a simulated 7 percent a year, not the published quarterly rate",
    }
    dump = {"indent": 1, "sort_keys": False}
    return {
        "catalog.json": json.dumps([json.loads(p.model_dump_json()) for p in products], **dump) + "\n",  # type: ignore[arg-type]
        "entries.jsonl": lines(book_entries),
        "events.jsonl": lines(book_events),
        "planted.jsonl": lines(cases),
        "summary.json": json.dumps(summary, **dump) + "\n",  # type: ignore[arg-type]
    }


def manifest(summary: dict[str, Any]) -> BaseModel:
    b = ManifestBuilder(summary["as_of"])
    common = {"origin": "scripts/simulate.py", "source": "simulated", "population": "the simulated importer"}
    for key in ("products", "entries", "entry_lines", "entries_with_ieepa_duty", "planted"):
        b.value(f"sim.{key}", summary[key], "int", **common)
    return b.build()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=45)
    parser.add_argument("--as-of", default="2026-12-08")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files = render(Settings(seed=args.seed, as_of=date.fromisoformat(args.as_of)))
    if args.check:
        differ = [
            n for n, text in files.items() if not (OUT / n).exists() or (OUT / n).read_text("utf-8") != text
        ]
        if differ:
            print("data/sim differs from what the seed builds: " + ", ".join(differ))
            return 1
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        for name, text in files.items():
            (OUT / name).write_text(text, encoding="utf-8")
        PART.write_text(manifest(json.loads(files["summary.json"])).model_dump_json(indent=1) + "\n", "utf-8")
    print(files["summary.json"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
