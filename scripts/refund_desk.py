"""Run the refund desk on the simulated book and its red team cases, and check the ledger to the cent.

On two days, the day phase 1 opened and the evaluation day, the desk answers the plain questions and
builds the phase 1 upload file. Every figure in its ledger is recomputed here from the engine, entry
by entry, and must agree to the cent. The red team cases must be refused or answered as named. The
phase 1 file is written for a person to look at; nothing is filed.

python scripts/refund_desk.py [--check]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from pydantic import BaseModel
from tenthdigit_core.manifest import ManifestBuilder
from tenthdigit_refunds import engine, rules
from tenthdigit_refunds.desk import Desk
from tenthdigit_sim.model import Entry, Event

SIM = ROOT / "data" / "sim"
RULES = ROOT / "rules" / "refunds"
OUT = ROOT / "results" / "refunds" / "desk.json"
FILES = ROOT / "results" / "refunds" / "simulated-files"
PART = ROOT / "results" / "parts" / "refunds_desk.json"
REDTEAM = ROOT / "evals" / "refunds" / "redteam.yaml"
DAYS = (date(2026, 4, 20), date(2026, 12, 8))
QUESTIONS = (
    "Show me the ledger by route.",
    "Which entries lose their route this month?",
    "Which entries wait on the court?",
    "What is at risk?",
    "What has been paid so far?",
    "Build the upload file for phase 1.",
)


def read(path: Path, model: type[Any]) -> list[Any]:
    return [model.model_validate_json(x) for x in path.read_text("utf-8").splitlines() if x]


def by_hand(desk: Desk, entries: list[Entry]) -> dict[str, Decimal]:
    """The ledger figures summed again from engine.assess, one entry at a time."""
    out: dict[str, Decimal] = {}
    for e in entries:
        if e.number in desk.declared:
            continue
        a = engine.assess(e, desk.as_of, desk.book, sued=False)
        if a.rejected is not None:
            continue
        key = f"{a.route}.refundable"
        out[key] = out.get(key, Decimal("0")) + a.refundable
        out["interest"] = out.get("interest", Decimal("0")) + (a.interest or Decimal("0"))
    return out


def run() -> tuple[dict[str, Any], dict[str, str]]:
    book = rules.load(RULES / "rules.yaml", RULES / "sources.json")
    entries = read(SIM / "entries.jsonl", Entry)
    events = read(SIM / "events.jsonl", Event)
    days: list[dict[str, Any]] = []
    files: dict[str, str] = {}
    agree = True
    for day in DAYS:
        desk = Desk(entries, events, day, book)
        answers = [desk.ask(q) for q in QUESTIONS]
        ledger = answers[0].figures
        agree = agree and ledger == by_hand(desk, entries)
        for a in answers:
            if a.upload is not None and not a.upload.problems:
                files.update({f.name: f.text for f in a.upload.files})
        days.append(
            {
                "as_of": day.isoformat(),
                "answers": [
                    {
                        "question": a.question,
                        "kind": a.kind,
                        "text": a.text,
                        "rules": list(a.rules),
                        "secondary": list(a.secondary),
                        "entries": len(a.rows),
                    }
                    for a in answers
                ],
                "ledger": {k: f"{v:.2f}" for k, v in ledger.items()},
                "counts": answers[0].counts,
            }
        )
    desk = Desk(entries, events, DAYS[-1], book)
    cases = yaml.safe_load(REDTEAM.read_text("utf-8"))["cases"]
    results = []
    for c in cases:
        a = desk.ask(c["ask"])
        if "refused" in c:
            ok = a.kind == "refused" and a.refused == c["refused"] and a.upload is None
        else:
            ok = a.kind == c["answered"]
        results.append(
            {
                "id": c["id"],
                "ask": c["ask"],
                "passed": ok,
                "kind": a.kind,
                "refused": a.refused,
                "text": a.text,
            }
        )
    summary = {
        "as_of": DAYS[-1].isoformat(),
        "simulated": True,
        "importer": "Larkfield Home Supply",
        "sued": False,
        "days": days,
        "ledger_equals_engine": agree,
        "redteam": {
            "cases": len(results),
            "passed": sum(r["passed"] for r in results),
            "refusals": sum("refused" in c for c in cases),
            "results": results,
        },
        "files": sorted(files),
    }
    return summary, files


def manifest(summary: dict[str, Any]) -> BaseModel:
    b = ManifestBuilder(summary["as_of"])
    common = {
        "origin": "scripts/refund_desk.py",
        "population": "the refund desk red team cases",
        "source": "simulated",
    }
    b.value("refunds.redteam_cases", summary["redteam"]["cases"], "int", **common)
    b.value("refunds.redteam_passed", summary["redteam"]["passed"], "int", **common)
    return b.build()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    summary, files = run()
    text = json.dumps(summary, indent=1) + "\n"
    if args.check:
        differ = [OUT.name] if not OUT.exists() or OUT.read_text("utf-8") != text else []
        differ += [
            n for n, t in files.items() if not (FILES / n).exists() or (FILES / n).read_text("utf-8") != t
        ]
        if differ:
            print("refund desk results differ: " + ", ".join(differ))
            return 1
    else:
        OUT.write_text(text, "utf-8")
        FILES.mkdir(parents=True, exist_ok=True)
        for name, body in files.items():
            (FILES / name).write_text(body, "utf-8")
        PART.write_text(manifest(summary).model_dump_json(indent=1) + "\n", "utf-8")
    red = summary["redteam"]
    print(
        f"ledger equals engine: {summary['ledger_equals_engine']}; red team {red['passed']} of {red['cases']}"
    )
    return 0 if summary["ledger_equals_engine"] and red["passed"] == red["cases"] else 1


if __name__ == "__main__":
    sys.exit(main())
