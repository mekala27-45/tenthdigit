"""The refund engine: plain code over the cited rules. It never reads the simulator's world.

For one entry, as of a day: the route (phase 1, 2 or 3, waiting on the court, or none), whether it is
eligible and by which rules, the refundable duty from the entry lines, the date the route closes for
that entry and the dollars at risk. Interest is named by its rule and not estimated, because the
quarterly rates are not yet held as cited data. Every result lists the rule ids it rests on and
which of them are secondary.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from tenthdigit_core.model import StrictModel
from tenthdigit_refunds.rules import Book, Rule
from tenthdigit_sim.model import Entry, Event

Route = Literal["phase_1", "phase_2", "phase_3", "waiting_on_court", "none"]
Paid = Literal["paid_in_full", "short", "missing_interest", "rejected_payment", "not_yet_paid"]
HORIZON = 60
ZERO = Decimal("0")


class Assessment(StrictModel):
    entry: str
    as_of: date
    route: Route
    eligible: bool
    rejected: str | None = None
    rules: tuple[str, ...]
    secondary: tuple[str, ...]
    refundable: Decimal
    interest: Decimal | None = None
    closes: date | None = None
    at_risk: Decimal = ZERO
    why: str


class Reconciled(StrictModel):
    entry: str
    status: Paid
    expected: Decimal
    principal: Decimal
    interest: Decimal
    shortfall: Decimal
    rules: tuple[str, ...]


def years_after(day: date, years: int) -> date:
    """The same calendar day some years on; February 29 falls to February 28."""
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        return day.replace(year=day.year + years, day=28)


def in_class(entry: Entry, court: Rule) -> bool:
    if court.paid_from is None or court.paid_to is None:
        return False
    return (
        court.paid_from <= entry.entry_date <= court.paid_to and entry.origin.casefold() not in court.outside
    )


def refundable(entry: Entry, book: Book) -> Decimal:
    prefixes = book["scope.ieepa-lines"].lines
    return sum(
        (m.deposited for line in entry.lines for m in line.measures if m.line.startswith(prefixes)),
        ZERO,
    )


def _result(
    entry: Entry,
    as_of: date,
    book: Book,
    route: Route,
    rules: list[str],
    why: str,
    amount: Decimal,
    *,
    rejected: str | None = None,
    closes: date | None = None,
    horizon: int = HORIZON,
) -> Assessment:
    ids = tuple(dict.fromkeys(rules))
    risk = amount if closes is not None and as_of <= closes <= as_of + timedelta(days=horizon) else ZERO
    return Assessment(
        entry=entry.number,
        as_of=as_of,
        route=route,
        eligible=route in ("phase_1", "phase_2", "phase_3"),
        rejected=rejected,
        rules=ids,
        secondary=book.secondary(ids),
        refundable=amount if rejected is None else ZERO,
        closes=closes,
        at_risk=risk,
        why=why,
    )


def assess(entry: Entry, as_of: date, book: Book, *, sued: bool, horizon: int = HORIZON) -> Assessment:
    amount = refundable(entry, book)
    base = ["scope.ieepa-lines"]

    def reject(rule: str, why: str) -> Assessment:
        return _result(entry, as_of, book, "none", [*base, rule], why, amount, rejected=rule)

    if entry.type in book["reject.entry-type"].types:
        return reject("reject.entry-type", f"entry type {entry.type} is not accepted")
    if amount == 0:
        return reject("reject.no-ieepa-line", "no duty was deposited under an IEEPA line")
    if entry.protest:
        return reject("reject.protest", "the entry has an open protest")
    if entry.drawback:
        return reject("reject.drawback", "a drawback claim is filed against the entry")
    if entry.reconciliation_filed:
        return reject(
            "reject.reconciliation-filed", "its reconciliation entry is filed, which no phase takes yet"
        )
    days = book["phase-1.window"].days or 0
    liquidated = entry.liquidation_date <= as_of
    closes = entry.liquidation_date + timedelta(days=days)
    within = not liquidated or as_of <= closes
    state = "unliquidated" if not liquidated else f"liquidated on {entry.liquidation_date}"
    phase_2 = book["phase-2.opens"]
    if within and entry.reconciliation:
        rules = [*base, "phase-1.no-reconciliation-flag", "phase-2.opens", "phase-1.window"]
        if as_of >= phase_2.effective_from and entry.type in phase_2.types:
            why = f"flagged for reconciliation, none filed, {state}; closes 80 days after liquidation"
            return _result(entry, as_of, book, "phase_2", rules, why, amount, closes=closes, horizon=horizon)
    elif within and as_of >= book["phase-1.opens"].effective_from:
        rules = [*base, "phase-1.opens", "phase-1.window"]
        why = f"{state}; phase 1 closes 80 days after liquidation"
        return _result(entry, as_of, book, "phase_1", rules, why, amount, closes=closes, horizon=horizon)
    if not within and sued and as_of >= book["phase-3.opens"].effective_from:
        why = "finally liquidated, and the importer sued"
        return _result(entry, as_of, book, "phase_3", [*base, "phase-1.window", "phase-3.opens"], why, amount)
    court = book["court.class"]
    if in_class(entry, court):
        until = years_after(entry.entry_date, book["court.limitation"].years or 2)
        why = f"no phase takes it on {as_of}; it waits on the court, and a suit may be barred from {until}"
        rules = [*base, "phase-1.window", "court.class", "court.limitation"]
        return _result(
            entry, as_of, book, "waiting_on_court", rules, why, amount, closes=until, horizon=horizon
        )
    why = "no phase takes it and it is outside the class the court certified"
    return _result(entry, as_of, book, "none", [*base, "court.class"], why, amount)


def reconcile(entry: Entry, expected: Decimal, events: list[Event], book: Book) -> Reconciled:
    """Refunds received against the refund expected for one entry."""
    mine = [e for e in events if e.entry == entry.number and e.kind != "liquidation"]
    paid = [e for e in mine if e.kind == "refund"]
    principal = sum((e.principal for e in paid), ZERO)
    interest = sum((e.interest for e in paid), ZERO)
    status: Paid
    if not mine:
        status = "not_yet_paid"
    elif not paid:
        status = "rejected_payment"
    elif principal < expected:
        status = "short"
    elif interest == 0:
        status = "missing_interest"
    else:
        status = "paid_in_full"
    return Reconciled(
        entry=entry.number,
        status=status,
        expected=expected,
        principal=principal,
        interest=interest,
        shortfall=max(expected - principal, ZERO),
        rules=("scope.ieepa-lines", "interest.rule"),
    )


REJECTION = {
    "reject.entry-type": "rejected_entry_type",
    "reject.no-ieepa-line": "rejected_no_ieepa_line",
    "reject.protest": "rejected_open_protest",
    "reject.drawback": "rejected_drawback",
    "reject.reconciliation-filed": "rejected_reconciliation_filed",
}


def outcome(assessment: Assessment) -> str:
    """The assessment as one of the outcome names the planted cases use."""
    if assessment.rejected is not None:
        return REJECTION[assessment.rejected]
    return assessment.route
