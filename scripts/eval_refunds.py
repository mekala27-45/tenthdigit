"""Run the refund engine over the planted cases and write the twenty worked examples.

The planted cases carry the outcome the simulated world gives each entry. The engine reads only the
cited rules in rules/refunds/, so every match is the rules agreeing with the world, and every miss
is named. The worked examples are written with their arithmetic done here by plain sums and date
additions, not by the engine, so a person can check them by hand and the tests can hold the engine
to them.

python scripts/eval_refunds.py [--check]
"""

from __future__ import annotations

import argparse
import calendar
import json
import re
import sys
from collections import Counter
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from pydantic import BaseModel
from tenthdigit_core.manifest import ManifestBuilder
from tenthdigit_refunds import engine, rules
from tenthdigit_sim.model import PAYMENTS, Planted

RULES = ROOT / "rules" / "refunds"
PLANTED = ROOT / "data" / "sim" / "planted.jsonl"
OUT = ROOT / "results" / "refunds" / "eval.json"
PART = ROOT / "results" / "parts" / "refunds.json"
EXAMPLES = ROOT / "evals" / "refunds" / "examples.yaml"
PICK = (
    *(f"{o}-0{n}" for o in ("phase_1", "phase_2", "phase_3", "waiting_on_court") for n in (1, 2)),
    "phase_1-03",
    "waiting_on_court-03",
    *(
        f"{o}-01"
        for o in (
            "rejected_entry_type",
            "rejected_no_ieepa_line",
            "rejected_open_protest",
            "rejected_drawback",
            "rejected_reconciliation_filed",
        )
    ),
    *(f"{o}-01" for o in PAYMENTS),
)
PLUS = re.compile(r"\+\s*(\d+(?:\.\d+)?)%")
WINDOW_DAYS = 80
SUIT_YEARS = 2


def read_planted() -> list[Planted]:
    return [Planted.model_validate_json(line) for line in PLANTED.read_text("utf-8").splitlines() if line]


def verdict(p: Planted, book: rules.Book) -> tuple[str, Decimal, engine.Assessment]:
    a = engine.assess(p.entry, p.as_of, book, sued=p.sued)
    if p.outcome in PAYMENTS:
        return engine.reconcile(p.entry, p.expected_principal, list(p.events), book).status, a.refundable, a
    return engine.outcome(a), a.refundable, a


def deposits(p: Planted, prefixes: tuple[str, ...]) -> list[tuple[str, Decimal]]:
    """Each deposit under an IEEPA line, with the value times the added rate written out."""
    out: list[tuple[str, Decimal]] = []
    for line in p.entry.lines:
        for m in line.measures:
            if not (m.line.startswith(prefixes) and m.deposited > 0):
                continue
            rate = PLUS.search(m.rate)
            sum_text = (
                f"{line.value:.2f} x {rate.group(1)}% = {m.deposited:.2f}" if rate else f"{m.deposited:.2f}"
            )
            out.append((f"{m.line} on {line.product}, {line.units} units: {sum_text}", m.deposited))
    return out


def written_sum(parts: list[Decimal]) -> str:
    if not parts:
        return "0.00, no duty deposited under an IEEPA line"
    if len(parts) == 1:
        return f"{parts[0]:.2f}"
    return " + ".join(f"{x:.2f}" for x in parts) + f" = {sum(parts, Decimal('0')):.2f}"


def written_interest(amount: Decimal, start: date, end: date, periods: tuple[Any, ...]) -> str:
    """Daily compounding written as one factor per run of days at one corporate rate and year length."""
    runs: list[list[Any]] = []
    day = start
    while day < end:
        (p,) = [p for p in periods if p.start <= day <= p.end]
        year = 366 if calendar.isleap(day.year) else 365
        key = (p.corporate_overpayment, year)
        if runs and tuple(runs[-1][:2]) == key:
            runs[-1][2] += 1
        else:
            runs.append([*key, 1])
        day += timedelta(days=1)
    factor = Decimal(1)
    for rate, year, days in runs:
        factor *= (1 + rate / 100 / year) ** days
    owed = (amount * factor - amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    terms = " x ".join(f"(1 + {rate / 100}/{year})^{days}" for rate, year, days in runs)
    return f"{amount:.2f} x {terms} - {amount:.2f} = {owed:.2f}, from {start} to {end}"


def example(p: Planted, prefixes: tuple[str, ...], periods: tuple[Any, ...]) -> dict[str, Any]:
    paid = deposits(p, prefixes)
    e = p.entry
    out: dict[str, Any] = {
        "id": p.id,
        "simulated": True,
        "as_of": p.as_of.isoformat(),
        "entry": e.number,
        "type": e.type,
        "entry_date": e.entry_date.isoformat(),
        "origin": e.origin,
        "liquidation_date": e.liquidation_date.isoformat(),
        "flags": [
            k for k in ("reconciliation", "reconciliation_filed", "protest", "drawback") if getattr(e, k)
        ],
        "sued": p.sued,
        "deposited": [where for where, _ in paid],
        "refundable": written_sum([a for _, a in paid]),
        "expected": p.outcome,
        "why": p.why,
    }
    if p.outcome in ("phase_1", "phase_2", "phase_3", "waiting_on_court"):
        out["interest"] = written_interest(
            sum((a for _, a in paid), Decimal("0")), e.entry_date, p.as_of, periods
        )
    if p.outcome in ("phase_1", "phase_2"):
        closes = e.liquidation_date + timedelta(days=WINDOW_DAYS)
        out["closes"] = f"{e.liquidation_date} + {WINDOW_DAYS} days = {closes}"
    if p.outcome == "waiting_on_court":
        until = e.entry_date.replace(year=e.entry_date.year + SUIT_YEARS)
        out["closes"] = f"{e.entry_date} + {SUIT_YEARS} years = {until}"
    if p.outcome in PAYMENTS:
        got = [x for x in p.events if x.kind == "refund"]
        principal = sum((x.principal for x in got), Decimal("0"))
        out["received"] = [
            f"{x.kind} on {x.on}: principal {x.principal:.2f}, interest {x.interest:.2f}" for x in p.events
        ]
        out["shortfall"] = (
            f"{p.expected_principal:.2f} - {principal:.2f} = {max(p.expected_principal - principal, 0):.2f}"
        )
    return out


def render() -> tuple[dict[str, Any], str]:
    book = rules.load(RULES / "rules.yaml", RULES / "sources.json")
    prefixes = book["scope.ieepa-lines"].lines
    cases = read_planted()
    matched: Counter[str] = Counter()
    planted: Counter[str] = Counter()
    misses: list[dict[str, str]] = []
    cents_off = 0
    for p in cases:
        got, amount, a = verdict(p, book)
        planted[p.outcome] += 1
        routed = p.outcome in ("phase_1", "phase_2", "phase_3", "waiting_on_court")
        if routed and amount != p.expected_principal:
            cents_off += 1
        if got == p.outcome and (not routed or amount == p.expected_principal):
            matched[p.outcome] += 1
        else:
            misses.append({"id": p.id, "expected": p.outcome, "got": got, "why": a.why})
    rules_all = book.by_id.values()
    summary = {
        "as_of": max(p.as_of for p in cases).isoformat(),
        "planted": len(cases),
        "matched": sum(matched.values()),
        "amounts_off": cents_off,
        "by_outcome": {k: {"planted": planted[k], "matched": matched[k]} for k in sorted(planted)},
        "misses": misses,
        "rules": len(book.by_id),
        "rules_primary": sum(r.verification == "primary" for r in rules_all),
        "rules_secondary": sum(r.verification == "secondary" for r in rules_all),
        "quotes_checked": sum(len(r.quotes) for r in rules_all if r.verification == "primary"),
        "read": book.read.isoformat(),
        "simulated": True,
    }
    by_id = {p.id: p for p in cases}
    examples = {
        "about": (
            "Twenty worked refund examples on simulated entries of Larkfield Home Supply, a fictional "
            "importer. Each sum and date is written out so a person can check it with a calculator. "
            "Closing dates add 80 days to the liquidation date for phases 1 and 2, and two years to the "
            "entry date for an entry that waits on the court. Interest is compounded daily from the entry "
            "date to the as of date at the corporate overpayment rate for each quarter, one factor for "
            "each run of days at one rate."
        ),
        "examples": [example(by_id[i], prefixes, book["interest.rates"].periods) for i in PICK],
    }
    text = yaml.safe_dump(examples, sort_keys=False, allow_unicode=False, width=110)
    return summary, text


def manifest(summary: dict[str, Any]) -> BaseModel:
    b = ManifestBuilder(summary["as_of"])
    common = {"origin": "scripts/eval_refunds.py", "population": "the planted refund cases"}
    b.value("refunds.planted", summary["planted"], "int", source="simulated", **common)
    b.value("refunds.matched", summary["matched"], "int", source="simulated", **common)
    rule_common = {"origin": "rules/refunds/rules.yaml", "population": "the refund rules", "source": "build"}
    for key in ("rules", "rules_primary", "rules_secondary", "quotes_checked"):
        b.value(f"refunds.{key}", summary[key], "int", **rule_common)
    return b.build()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    summary, examples = render()
    text = json.dumps(summary, indent=1) + "\n"
    if args.check:
        differ = [
            p.name
            for p, t in ((OUT, text), (EXAMPLES, examples))
            if not p.exists() or p.read_text("utf-8") != t
        ]
        if differ:
            print("refund results differ from what the engine gives: " + ", ".join(differ))
            return 1
    else:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(text, "utf-8")
        EXAMPLES.write_text(examples, "utf-8")
        PART.write_text(manifest(summary).model_dump_json(indent=1) + "\n", "utf-8")
    print(
        f"{summary['matched']} of {summary['planted']} planted cases match; {len(summary['misses'])} misses"
    )
    return 0 if not summary["misses"] else 1


if __name__ == "__main__":
    sys.exit(main())
