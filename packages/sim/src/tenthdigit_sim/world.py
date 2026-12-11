"""The world the simulator plays: dates and rules from SPEC section 5 and the CBP messages on CAPE.

These facts come mostly from secondary sources and are not confirmed against a primary source. They
drive the simulated world only: which entries the customs agency refunds, and when. The refund rules
in rules/refunds/ are where each fact is cited and its verification level is stated, and the refund
engine reads those rules, never this module. Planted cases compare the two.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from tenthdigit_sim.model import Entry

CENT = Decimal("0.01")

IEEPA_PREFIXES = ("9903.01.", "9903.02.")
COLLECTION_ENDS = date(2026, 2, 20)
PHASE_1_OPENS = date(2026, 4, 20)
PHASE_2_OPENS = date(2026, 6, 29)
PHASE_3_OPENS = date(2026, 10, 6)
CLASS_FROM = date(2025, 2, 1)
CLASS_TO = date(2026, 2, 19)
PHASE_1_DAYS = 80
REJECTED_TYPES = frozenset({"08", "09", "23", "47"})
OUTSIDE_CLASS = frozenset({"brazil", "india"})

SIMULATED_INTEREST = Decimal("0.07")
"""A simulated yearly rate, simple interest. Not the quarterly rate the agency publishes."""


def cents(x: Decimal) -> Decimal:
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def is_ieepa(line: str) -> bool:
    return line.startswith(IEEPA_PREFIXES)


def ieepa_paid(entry: Entry) -> Decimal:
    return sum(
        (m.deposited for line in entry.lines for m in line.measures if is_ieepa(m.line)),
        Decimal("0"),
    )


def blocked(entry: Entry) -> str | None:
    """Why the portal rejects the entry outright, or None."""
    if entry.type in REJECTED_TYPES:
        return "rejected_entry_type"
    if ieepa_paid(entry) == 0:
        return "rejected_no_ieepa_line"
    if entry.protest:
        return "rejected_open_protest"
    if entry.drawback:
        return "rejected_drawback"
    if entry.reconciliation_filed:
        return "rejected_reconciliation_filed"
    return None


def route(entry: Entry, on: date, sued: bool) -> str | None:
    """The route open to the entry on a day in this world, or None when no route is open yet.

    Phases 1 and 2 take entries that are unliquidated or liquidated within 80 days. Phase 1 leaves
    out entries flagged for reconciliation, which phase 2 takes when no reconciliation entry is filed.
    Phase 3 takes finally liquidated entries of importers that sued. Any other entry inside the class
    window waits on the court.
    """
    if blocked(entry) is not None:
        return None
    within = not entry.liquidated(on) or on - entry.liquidation_date <= timedelta(days=PHASE_1_DAYS)
    if within and entry.reconciliation and on >= PHASE_2_OPENS:
        return "phase_2"
    if within and not entry.reconciliation and on >= PHASE_1_OPENS:
        return "phase_1"
    if not within and sued and on >= PHASE_3_OPENS:
        return "phase_3"
    if CLASS_FROM <= entry.entry_date <= CLASS_TO and entry.origin.casefold() not in OUTSIDE_CLASS:
        return "waiting_on_court"
    return None


def interest(principal: Decimal, deposited: date, paid: date) -> Decimal:
    days = Decimal((paid - deposited).days)
    return cents(principal * SIMULATED_INTEREST * days / Decimal(365))
