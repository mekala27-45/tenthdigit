"""Assemble results/manifest.json from the ledger, the definition of done and the parts each step saved.

Each step that produces a number writes results/parts/<step>.json in the manifest shape. This script
merges them once, adds the ledger and the definition of done as tables, and writes the manifest that
every document and page renders from. It refuses a part that writes a key another part wrote.

python scripts/build_manifest.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

import yaml
from tenthdigit_core.ledger import Ledger
from tenthdigit_core.ledger import load as load_ledger
from tenthdigit_core.manifest import Manifest, ManifestBuilder, write

LEDGER = Path("evidence/ledger.yaml")
PRICES = Path("providers/prices.yaml")
DONE = Path("evidence/done.yaml")
PARTS = Path("results/parts")


def done_rows(root: Path, ledger: Ledger) -> list[list[str | int | None]]:
    """One row per item of the definition of done: done only when every capability it needs ran."""
    data = yaml.safe_load((root / DONE).read_text(encoding="utf-8"))
    rows: list[list[str | int | None]] = []
    for item in data["items"]:
        needs = [ledger.get(cid) for cid in item["needs"]]
        status = "done" if needs and all(c.status == "ran" for c in needs) else "not done"
        evidence = ", ".join(dict.fromkeys(c.evidence for c in needs if c.evidence)) or "none yet"
        rows.append([item["n"], item["phase"], status, item["text"], evidence])
    return rows


def build(root: Path) -> Manifest:
    ledger = load_ledger(root / LEDGER, root)
    builder = ManifestBuilder(as_of=_as_of(root))
    builder.table(
        "ledger.capabilities",
        ["Capability", "Phase", "Status", "Date", "Evidence"],
        ["text", "int", "text", "text", "text"],
        [[c.title, c.phase, c.status, c.date, c.evidence] for c in ledger.capabilities],
        origin="scripts/build_manifest.py",
        population="every capability in evidence/ledger.yaml",
        source="ledger",
    )
    rows = done_rows(root, ledger)
    builder.table(
        "done.items",
        ["Item", "Phase", "Status", "What", "Evidence"],
        ["int", "int", "text", "text", "text"],
        rows,
        origin="scripts/build_manifest.py",
        population="the definition of done in evidence/done.yaml",
        source="ledger",
    )
    counts = {
        s: sum(1 for c in ledger.capabilities if c.status == s) for s in ("ran", "local only", "not built")
    }
    for status, count in counts.items():
        builder.value(
            f"ledger.count.{status.replace(' ', '_')}",
            count,
            "int",
            origin="scripts/build_manifest.py",
            population="capabilities in the ledger",
            source="ledger",
        )
    builder.value(
        "ledger.count.all",
        len(ledger.capabilities),
        "int",
        origin="scripts/build_manifest.py",
        population="capabilities in the ledger",
        source="ledger",
    )
    builder.value(
        "done.count.done",
        sum(1 for r in rows if r[2] == "done"),
        "int",
        origin="scripts/build_manifest.py",
        population="items in the definition of done",
        source="ledger",
    )
    builder.value(
        "done.count.all",
        len(rows),
        "int",
        origin="scripts/build_manifest.py",
        population="items in the definition of done",
        source="ledger",
    )
    builder.value(
        "method.interval_level",
        0.95,
        "pct0",
        origin="packages/bench/src/tenthdigit_bench/metrics.py",
        population="every bootstrap interval reported",
        source="build",
        note="percentile bootstrap, fixed seed",
    )
    for c in ledger.capabilities:
        if c.status == "not built":
            continue
        for key, number in sorted(c.numbers.items()):
            fmt = "text" if isinstance(number, str) else "int" if isinstance(number, int) else "float3"
            builder.value(
                f"cap.{c.id}.{key}",
                number,
                fmt,
                origin=c.evidence or "evidence/ledger.yaml",
                population=c.title,
                source="ledger",
                note=f"workflow run {c.workflow_run}" if c.workflow_run else c.note,
            )
    prices = yaml.safe_load((root / PRICES).read_text(encoding="utf-8"))["prices"]
    builder.table(
        "providers.price_book",
        ["Provider", "Model", "Input per million", "Output per million", "Read on", "Read from"],
        ["text", "text", "text", "text", "text", "text"],
        [
            [p[k] for k in ("provider", "model", "input_per_million", "output_per_million")]
            + [str(p["read_on"]), p["verification"]]
            for p in prices
        ],
        origin=PRICES.as_posix(),
        population="every model in the price book, in US dollars at the paid list price",
        source="build",
    )
    for part in sorted((root / PARTS).glob("*.json")) if (root / PARTS).exists() else []:
        builder.merge(json.loads(part.read_text(encoding="utf-8")))
    return builder.build()


def _as_of(root: Path) -> str:
    data = yaml.safe_load((root / LEDGER).read_text(encoding="utf-8")) or {}
    return str(data.get("as_of", "unknown"))


def main() -> int:
    manifest = build(ROOT)
    write(manifest, ROOT / "results" / "manifest.json")
    print(f"manifest: {len(manifest.values)} values, {len(manifest.tables)} tables")
    return 0


if __name__ == "__main__":
    sys.exit(main())
