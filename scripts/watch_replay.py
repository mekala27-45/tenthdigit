"""Replay the watch over every 2026 release in order and score it against the schedule diff.

python scripts/watch_replay.py [--pairs A:B ...] [--check]

Each pair runs the watch pipeline with only what was known on the day the later release starts: the
store as of the day before and the day it starts (2026 releases start on strictly later days in name
order, so neither reading sees a later release), and only notices published in the window. Truth is
the schedule diff: a catalog product changed when the diff touches a line on its path or a chapter 99
line the duty engine attaches to it on either day. The watch found it when the product is in the
brief. Recall and precision are counted over products per release and over all releases.

There is no dollar truth apart from the engine itself, so the replay reports the priced effect and
counts the products left unpriced, and claims no dollar error. The release list names no source for
a release, so whether a cited notice matches it is not measured.

With --check, the pairs are run again and compared with results/watch/replay.json; nothing is
written. Without it, the results and the manifest part are written.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import timedelta
from decimal import Decimal
from itertools import pairwise
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tenthdigit_core.manifest import ManifestBuilder
from tenthdigit_duty import scope
from tenthdigit_duty.scope import Book
from tenthdigit_schedule.store import Store
from tenthdigit_sim.model import Product
from tenthdigit_watch import federal_register, notes, pipeline
from tenthdigit_watch.model import Note, Notice

STORE = ROOT / "data" / "stores" / "schedule"
RAW = ROOT / "data" / "raw" / "watch"
NOTES = ROOT / "rules" / "watch" / "notes.yaml"
SCOPE = ROOT / "rules" / "scope"
CATALOG = ROOT / "data" / "sim" / "catalog.json"
OUT = ROOT / "results" / "watch" / "replay.json"
PART = ROOT / "results" / "parts" / "watch_replay.json"
YEAR = "2026"
EXAMPLES = 5


def pairs_of_year(store: Store) -> list[tuple[str, str]]:
    names = [r["release"] for r in store.releases()]
    first = next(i for i, n in enumerate(names) if n.startswith(YEAR))
    return list(pairwise(names[first - 1 :]))


def truth(
    store: Store, catalog: Sequence[Product], book: Book | None, previous: str, release: str
) -> dict[str, list[str]]:
    """Products the diff touches, each with the codes that touched it."""
    starts = {r["release"]: r["valid_from"] for r in store.releases()}
    start = starts[release]
    changed = {r["code"] for r in store.diff(previous, release)}
    out: dict[str, list[str]] = {}
    for p in catalog:
        engaged = set(pipeline.path(p.code))
        for day in (start - timedelta(days=1), start):
            engaged |= {pipeline.digits(m.line.display) for m in pipeline.price(store, p, day, book).measures}
        hit = sorted(engaged & changed)
        if hit:
            out[p.id] = hit
    return out


def score(found: int, true: int, both: int) -> tuple[float | None, float | None]:
    recall = both / true if true else None
    precision = both / found if found else None
    return recall, precision


def one(
    store: Store,
    catalog: Sequence[Product],
    book: Book | None,
    known: Sequence[Notice],
    recorded: Sequence[Note],
    previous: str,
    release: str,
) -> dict[str, Any]:
    brief = pipeline.run(store, catalog, book, previous, release, known, recorded)
    real = truth(store, catalog, book, previous, release)
    seen = {i.product: i for i in brief.impacts}
    both = sorted(set(seen) & set(real))
    missed = sorted(set(real) - set(seen))
    extra = sorted(set(seen) - set(real))
    recall, precision = score(len(seen), len(real), len(both))
    diff = {r["code"]: r for r in store.diff(previous, release)}

    def fields(code: str) -> list[str]:
        row = diff[code]
        if row["change"] != "changed":
            return [row["change"]]
        return [f for f in pipeline.FIELDS if row.get(f"{f}_before") != row.get(f"{f}_after")]

    why: dict[str, int] = {}
    for m in missed:
        kinds = sorted({f for c in real[m] for f in fields(c)} or {"no field named"})
        key = " and ".join(kinds)
        why[key] = why.get(key, 0) + 1
    return {
        "previous": previous,
        "release": release,
        "valid_from": brief.valid_from.isoformat(),
        "lines_changed": brief.lines_changed,
        "chapter99_changed": brief.chapter99_changed,
        "truth": len(real),
        "found": len(seen),
        "both": len(both),
        "recall": recall,
        "precision": precision,
        "priced": len(seen) - brief.not_priced,
        "not_priced": brief.not_priced,
        "yearly_effect": str(brief.yearly_effect),
        "notices": [r.notice.document_number for r in brief.notices],
        "quiet": brief.quiet,
        "missed": [{"product": m, "codes": {c: fields(c) for c in real[m]}} for m in missed[:EXAMPLES]],
        "missed_count": len(missed),
        "missed_by_change": dict(sorted(why.items())),
        "extra": [{"product": e, "measures": [m.line for m in seen[e].measures]} for e in extra[:EXAMPLES]],
        "extra_count": len(extra),
    }


def run(only: Sequence[tuple[str, str]] | None) -> dict[str, Any]:
    store = Store(STORE)
    book = scope.load(SCOPE / "country_measures.yaml", SCOPE / "sources.json")
    catalog = [Product.model_validate(p) for p in json.loads(CATALOG.read_text(encoding="utf-8"))]
    known = federal_register.read(RAW)
    recorded = notes.load(NOTES)
    pairs = list(only) if only else pairs_of_year(store)
    rows = []
    for previous, release in pairs:
        row = one(store, catalog, book, known, recorded, previous, release)
        print(
            f"{release}: truth {row['truth']}, found {row['found']}, both {row['both']}, "
            f"priced {row['priced']}, not priced {row['not_priced']}"
        )
        rows.append(row)
    truth_n = sum(r["truth"] for r in rows)
    found_n = sum(r["found"] for r in rows)
    both_n = sum(r["both"] for r in rows)
    recall, precision = score(found_n, truth_n, both_n)
    why: dict[str, int] = {}
    for r in rows:
        for k, n in r["missed_by_change"].items():
            why[k] = why.get(k, 0) + n
    return {
        "as_of": max(r["valid_from"] for r in rows),
        "catalog": "simulated",
        "products": len(catalog),
        "notices_held": sum(
            n.publication_date.isoformat() <= max(r["valid_from"] for r in rows) for n in known
        ),
        "releases": len(rows),
        "loud": sum(not r["quiet"] for r in rows),
        "truth": truth_n,
        "found": found_n,
        "both": both_n,
        "recall": recall,
        "precision": precision,
        "priced_effect": str(sum((Decimal(r["yearly_effect"]) for r in rows), Decimal("0"))),
        "not_priced": sum(r["not_priced"] for r in rows),
        "missed_by_change": dict(sorted(why.items(), key=lambda kv: -kv[1])),
        "dollar_error": None,
        "dollar_error_note": "no dollar truth apart from the duty engine, so none is claimed",
        "source_match": None,
        "source_match_note": "the release list names no source for a release, so this is not measured",
        "pairs": rows,
    }


def manifest(summary: dict[str, Any]) -> Any:
    b = ManifestBuilder(summary["as_of"])
    common = {
        "origin": "scripts/watch_replay.py",
        "population": f"the {summary['products']} simulated products over the {YEAR} schedule releases",
        "source": "simulated",
    }
    b.value("watch.replay_releases", summary["releases"], "int", **common)
    b.value("watch.replay_truth", summary["truth"], "int", **common)
    b.value("watch.replay_found", summary["found"], "int", **common)
    b.value("watch.replay_recall", summary["recall"], "pct1", **common)
    b.value("watch.replay_precision", summary["precision"], "pct1", **common)
    b.value("watch.replay_not_priced", summary["not_priced"], "int", **common)
    b.table(
        "watch.replay_by_release",
        ["release", "starts", "truth", "found", "both", "not priced"],
        ["text", "text", "int", "int", "int", "int"],
        [
            [r["release"], r["valid_from"], r["truth"], r["found"], r["both"], r["not_priced"]]
            for r in summary["pairs"]
            if r["truth"] or r["found"]
        ],
        **common,
    )
    return b.build()


def parse_pairs(values: Sequence[str]) -> list[tuple[str, str]]:
    out = []
    for v in values:
        a, _, b = v.partition(":")
        if not a or not b:
            raise SystemExit(f"a pair is written A:B, not {v}")
        out.append((a, b))
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pairs", nargs="*", default=[])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    only = parse_pairs(args.pairs)
    if only and not args.check:
        raise SystemExit("pinned pairs are for --check; the full replay writes the results")
    summary = run(only or None)
    if args.check:
        stored = json.loads(OUT.read_text(encoding="utf-8"))
        held = {(r["previous"], r["release"]): r for r in stored["pairs"]}
        differ = [r["release"] for r in summary["pairs"] if held.get((r["previous"], r["release"])) != r]
        if differ or (not only and summary != stored):
            print("watch replay differs: " + (", ".join(differ) or "the totals"))
            return 1
        print(f"watch replay matches the stored results on {len(summary['pairs'])} releases")
        return 0
    OUT.write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    PART.write_text(manifest(summary).model_dump_json(indent=1) + "\n", encoding="utf-8")
    print(f"recall {summary['recall']}, precision {summary['precision']} over {summary['releases']} releases")
    return 0


if __name__ == "__main__":
    sys.exit(main())
