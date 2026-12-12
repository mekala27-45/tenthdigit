"""The value estimate for the simulated importer: refunds at stake and misclassification exposure.

Every figure comes from code over the simulated book: the refund desk for refunds, the duty engine on
the stored schedule for exposure. Nothing is typed by hand, and every assumption is written into the
result next to the figure it shapes.

Refunds. Two days are read: the day the first refund route opened, and the evaluation day. On the
evaluation day the money still to recover is a range. The low end is the shortfall the reconciliation
found on entries with a refund on record, plus the interest those entries never received: interest to
the payment day where a refund came with no interest, and interest to the evaluation day where the
payment was rejected. The high end adds every entry that waits on the court, with its estimated
interest, because the court's ruling is not guessed.

Exposure. For each entry line, every other ten digit line under the same six digit subheading in force
on the entry date is priced with the same origin, value and facts. The gap between the declared line
and the dearest sibling is what a reclassification inside the subheading could add; the gap to the
cheapest is what the importer may have overpaid. Only the base rate and measures the engine applies
are counted: a measure that depends on facts is left out, and a sibling whose base rate needs a
quantity has no figure and is counted as such.

python scripts/engagement_value.py [--check]
"""

from __future__ import annotations

import argparse
import json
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
from tenthdigit_duty import DutyRequest, assess, scope
from tenthdigit_refunds import engine, rules
from tenthdigit_refunds.desk import Desk
from tenthdigit_schedule.store import Store
from tenthdigit_sim import world
from tenthdigit_sim.model import Entry, Event, Product

SIM = ROOT / "data" / "sim"
STORE = ROOT / "data" / "stores" / "schedule"
RULES = ROOT / "rules" / "refunds"
SCOPE = ROOT / "rules" / "scope"
OUT = ROOT / "results" / "engagement" / "value.json"
PART = ROOT / "results" / "parts" / "engagement_value.json"
OPENING = date(2026, 4, 20)
EVALUATION = date(2026, 12, 8)
ZERO = Decimal("0")

ASSUMPTIONS = (
    "The importer, its products, entries, refunds and payments are simulated from one seed.",
    "The importer did not sue, so the third refund route is not open to it.",
    "The shortfall on entries with a refund on record can be recovered by following up with customs.",
    "Interest those entries never received is owed: to the payment day where a refund came with no "
    "interest, and to the evaluation day where the payment was rejected, at the cited quarterly rates "
    "for a corporation.",
    "The court's ruling on entries that wait on it is not guessed: they count as nothing at the low end "
    "and in full, with estimated interest, at the high end.",
    "A misclassification stays inside the six digit subheading of the declared line.",
    "Only the base rate and the measures the engine applies are counted, as the simulator deposits them: "
    "a measure that depends on facts is left out, and so is a measure under the orders the court set "
    "aside once collection ended.",
    "No penalty or interest on underpaid duty is added to the exposure.",
)


def read(path: Path, model: type[Any]) -> list[Any]:
    return [model.model_validate_json(x) for x in path.read_text("utf-8").splitlines() if x]


def cents(x: Decimal) -> str:
    return f"{x:.2f}"


def unpaid_interest(
    entries: list[Entry], events: list[Event], paid: tuple[engine.Reconciled, ...], book: rules.Book
) -> tuple[Decimal, int]:
    """Interest owed on entries whose refund came with none, or whose payment was rejected."""
    by_number = {e.number: e for e in entries}
    total, count = ZERO, 0
    for r in paid:
        if r.status not in ("missing_interest", "rejected_payment"):
            continue
        entry = by_number[r.entry]
        days = [e.on for e in events if e.entry == r.entry and e.kind == "refund"]
        end = min(days) if r.status == "missing_interest" else EVALUATION
        amount = r.principal if r.status == "missing_interest" else r.expected
        owed = engine.interest(amount, entry.entry_date, end, book["interest.rates"])
        if owed is None:
            raise ValueError(f"{r.entry}: no cited interest rate covers {entry.entry_date} to {end}")
        total += max(owed - r.interest, ZERO)
        count += 1
    return total, count


def refunds(entries: list[Entry], events: list[Event]) -> dict[str, Any]:
    book = rules.load(RULES / "rules.yaml", RULES / "sources.json")
    opening = Desk(entries, events, OPENING, book)
    routed = [a for a in opening.open if a.rejected is None]
    first = [a for a in routed if a.route == "phase_1"]
    at_risk = [a for a in opening.open if a.at_risk > 0]
    evaluation = Desk(entries, events, EVALUATION, book)
    paid = evaluation.paid("What has been paid so far?")
    court = [a for a in evaluation.open if a.route == "waiting_on_court"]
    court_duty = sum((a.refundable for a in court), ZERO)
    court_interest = sum((a.interest or ZERO for a in court), ZERO)
    shortfall = paid.figures["shortfall"]
    unpaid, unpaid_entries = unpaid_interest(entries, events, paid.paid, book)
    return {
        "opening": {
            "as_of": OPENING.isoformat(),
            "first_route_entries": len(first),
            "first_route_refundable": cents(sum((a.refundable for a in first), ZERO)),
            "at_risk_entries": len(at_risk),
            "at_risk": cents(sum((a.at_risk for a in at_risk), ZERO)),
            "horizon_days": opening.horizon,
        },
        "evaluation": {
            "as_of": EVALUATION.isoformat(),
            "paid_entries": len(paid.paid),
            "paid_by_status": paid.counts,
            "received": cents(paid.figures["received"]),
            "shortfall": cents(shortfall),
            "court_entries": len(court),
            "court_refundable": cents(court_duty),
            "court_interest": cents(court_interest),
            "unpaid_interest_entries": unpaid_entries,
            "unpaid_interest": cents(unpaid),
        },
        "to_recover": {
            "low": cents(shortfall + unpaid),
            "high": cents(shortfall + unpaid + court_duty + court_interest),
        },
    }


def applied(
    store: Store, code: str, line: Any, entry: Entry, product: Product, book: scope.Book
) -> Decimal | None:
    request = DutyRequest(
        code=code, origin=line.origin, entry_date=entry.entry_date, value=line.value, facts=product.facts
    )
    duty = assess(store, request, book)
    if duty.base.amount is None:
        return None
    collected = [
        m.amount
        for m in duty.applied()
        if not (world.is_ieepa(m.line.display) and entry.entry_date >= world.COLLECTION_ENDS)
    ]
    return duty.base.amount + sum(collected, ZERO)


def exposure(entries: list[Entry], products: dict[str, Product]) -> dict[str, Any]:
    store = Store(STORE)
    book = scope.load(SCOPE / "country_measures.yaml", SCOPE / "sources.json")
    siblings: dict[tuple[str, date], list[str]] = {}
    counts: Counter[str] = Counter()
    up = down = declared_total = ZERO
    for entry in entries:
        for line in entry.lines:
            counts["lines"] += 1
            product = products[line.product]
            declared = applied(store, line.code, line, entry, product, book)
            if declared is None:
                counts["declared line with no figure"] += 1
                continue
            key = (line.code[:7], entry.entry_date)
            if key not in siblings:
                rows = store.children(line.code[:7], entry.entry_date)
                siblings[key] = sorted({r["code"] for r in rows if len(r["code"]) == 10})
            others = [c for c in siblings[key] if c != line.code.replace(".", "")]
            figures = []
            for code in others:
                duty = applied(store, code, line, entry, product, book)
                if duty is None:
                    counts["sibling with no figure"] += 1
                else:
                    figures.append(duty)
            counts["lines priced"] += 1
            declared_total += declared
            if not figures:
                counts["lines with no priced sibling"] += 1
                continue
            counts["lines with a priced sibling"] += 1
            up += max(ZERO, max(figures) - declared)
            down += max(ZERO, declared - min(figures))
    return {
        "counts": dict(sorted(counts.items())),
        "declared": cents(declared_total),
        "up": cents(up),
        "down": cents(down),
    }


def run() -> dict[str, Any]:
    entries = read(SIM / "entries.jsonl", Entry)
    events = read(SIM / "events.jsonl", Event)
    catalog = json.loads((SIM / "catalog.json").read_text("utf-8"))
    products = {p["id"]: Product.model_validate(p) for p in catalog}
    summary = json.loads((SIM / "summary.json").read_text("utf-8"))
    result: dict[str, Any] = {
        "as_of": EVALUATION.isoformat(),
        "simulated": True,
        "importer": summary["importer"],
        "seed": summary["seed"],
        "assumptions": list(ASSUMPTIONS),
        "book": {
            "entries": summary["entries"],
            "entry_lines": summary["entry_lines"],
            "value": summary["value"],
            "deposited": summary["deposited"],
            "ieepa_deposited": summary["ieepa_deposited"],
        },
        "refunds": refunds(entries, events),
        "exposure": exposure(entries, products),
    }
    result["declared_equals_deposited"] = result["exposure"]["declared"] == summary["deposited"]
    return result


OPEN = "entries open on the first route on its opening day"
RISK = "entries whose route closes within the horizon of the opening day"
PAID = "entries with a refund on record on the evaluation day"
COURT = "entries that wait on the court on the evaluation day"
RECOVER = "money still to recover on the evaluation day"
UNPAID = "entries whose refund came with no interest or whose payment was rejected"
BOOK = "the simulated importer's entries"
SIBLING = "entry lines with a priced sibling in their subheading"


def manifest(result: dict[str, Any]) -> BaseModel:
    b = ManifestBuilder(result["as_of"])
    common = {"origin": "scripts/engagement_value.py", "source": "simulated"}
    r, e = result["refunds"], result["exposure"]
    o, v, c = r["opening"], r["evaluation"], e["counts"]
    money = [
        ("value.book.value", result["book"]["value"], BOOK),
        ("value.book.deposited", result["book"]["deposited"], BOOK),
        ("value.book.ieepa_deposited", result["book"]["ieepa_deposited"], BOOK),
        ("value.opening.first_route_refundable", o["first_route_refundable"], OPEN),
        ("value.opening.at_risk", o["at_risk"], RISK),
        ("value.evaluation.received", v["received"], PAID),
        ("value.evaluation.shortfall", v["shortfall"], PAID),
        ("value.evaluation.court_refundable", v["court_refundable"], COURT),
        ("value.evaluation.court_interest", v["court_interest"], COURT),
        ("value.evaluation.unpaid_interest", v["unpaid_interest"], UNPAID),
        ("value.to_recover.low", r["to_recover"]["low"], RECOVER),
        ("value.to_recover.high", r["to_recover"]["high"], RECOVER),
        ("value.exposure.declared", e["declared"], "entry lines priced on the declared line"),
        ("value.exposure.up", e["up"], SIBLING),
        ("value.exposure.down", e["down"], SIBLING),
    ]
    for key, amount, population in money:
        b.value(key, float(amount), "usd0", population=population, **common)
    ints = [
        ("value.book.entries", result["book"]["entries"], BOOK),
        ("value.book.entry_lines", result["book"]["entry_lines"], BOOK),
        ("value.opening.first_route_entries", o["first_route_entries"], OPEN),
        ("value.opening.at_risk_entries", o["at_risk_entries"], RISK),
        ("value.opening.horizon_days", o["horizon_days"], "the refund desk's horizon"),
        ("value.evaluation.paid_entries", v["paid_entries"], PAID),
        ("value.evaluation.court_entries", v["court_entries"], COURT),
        ("value.evaluation.unpaid_interest_entries", v["unpaid_interest_entries"], UNPAID),
        ("value.exposure.lines", c.get("lines", 0), BOOK),
        ("value.exposure.lines_priced", c.get("lines priced", 0), BOOK),
        ("value.exposure.lines_with_sibling", c.get("lines with a priced sibling", 0), BOOK),
        ("value.exposure.siblings_unpriced", c.get("sibling with no figure", 0), BOOK),
        ("value.exposure.lines_alone", c.get("lines with no priced sibling", 0), BOOK),
    ]
    ints += [(f"value.evaluation.{status}", n, PAID) for status, n in v["paid_by_status"].items()]
    for key, n, population in ints:
        b.value(key, n, "int", population=population, **common)
    return b.build()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = run()
    text = json.dumps(result, indent=1) + "\n"
    part = manifest(result).model_dump_json(indent=1) + "\n"
    if args.check:
        if not OUT.exists() or OUT.read_text("utf-8") != text:
            print("the value estimate differs from results/engagement/value.json")
            return 1
        if not PART.exists() or PART.read_text("utf-8") != part:
            print("the value estimate's manifest part differs from the stored one")
            return 1
    else:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(text, "utf-8")
        PART.write_text(part, "utf-8")
    r, e = result["refunds"]["to_recover"], result["exposure"]
    print(f"to recover {r['low']} to {r['high']}; exposure up {e['up']}, down {e['down']}; {e['counts']}")
    if not result["declared_equals_deposited"]:
        print("the declared lines do not add up to the duty the simulator deposited")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
