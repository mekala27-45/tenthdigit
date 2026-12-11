"""Planted cases: entries built to have one known outcome each, ten for every outcome.

Each case sets the facts that decide its outcome by hand (entry date, liquidation date, entry type,
flags, whether the importer sued) and then checks the simulated world agrees, so a case that does not
have the outcome it was built for fails the build rather than entering the set. The refund engine is
scored against these cases and never sees how they were made.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Iterator
from datetime import date, timedelta
from decimal import Decimal

from tenthdigit_duty.scope import Book
from tenthdigit_schedule.store import Store

from tenthdigit_sim import world
from tenthdigit_sim.build import entry
from tenthdigit_sim.model import PAYMENTS, REJECTIONS, ROUTES, Entry, Event, Outcome, Planted, Product

PER_OUTCOME = 10
PREFIX = "Z9P"
EARLY = date(2026, 5, 15)
SUMMER = date(2026, 7, 15)
AUTUMN = date(2026, 10, 20)
LATE = date(2026, 12, 8)
TYPES = ("08", "09", "23", "47")


class Builder:
    def __init__(self, store: Store, book: Book, products: list[Product], rng: random.Random) -> None:
        self.store, self.book, self.products, self.rng = store, book, products, rng
        self.n = 0
        self.ieepa = [p for p in products if p.origin in ("China", "Mexico", "Canada") and not p.facts]
        self.other = [p for p in products if p.origin in ("Italy", "Vietnam", "India")]

    def make(self, pool: list[Product], day: date, kind: str = "01") -> Entry:
        for _ in range(50):
            self.n += 1
            product = self.rng.choice(pool)
            e = entry(self.store, self.book, [product], self.n, day, self.rng, prefix=PREFIX, kind=kind)
            if e is not None and (pool is self.other or world.ieepa_paid(e) > 0):
                return e
        raise RuntimeError(f"no product in the pool gives an entry on {day}")

    def day(self, start: date, end: date) -> date:
        return start + timedelta(days=self.rng.randrange((end - start).days + 1))


def _liquidated(e: Entry, as_of: date, low: int, high: int, rng: random.Random) -> Entry:
    return e.model_copy(update={"liquidation_date": as_of - timedelta(days=rng.randint(low, high))})


def cases(b: Builder) -> Iterator[Planted]:
    rng = b.rng
    window = (date(2025, 4, 1), date(2026, 1, 31))

    def case(
        outcome: Outcome,
        i: int,
        as_of: date,
        e: Entry,
        why: str,
        sued: bool = False,
        events: tuple[Event, ...] = (),
    ) -> Planted:
        return Planted(
            id=f"{outcome}-{i + 1:02d}",
            outcome=outcome,
            as_of=as_of,
            sued=sued,
            entry=e,
            events=events,
            expected_principal=world.ieepa_paid(e) if world.blocked(e) is None else Decimal("0"),
            why=why,
        )

    for i in range(PER_OUTCOME):
        e = b.make(b.ieepa, b.day(*window))
        if i % 2 == 0:
            e = e.model_copy(update={"liquidation_date": EARLY + timedelta(days=rng.randint(10, 200))})
            why = "unliquidated on the as of date"
        else:
            e = _liquidated(e, EARLY, 10, 75, rng)
            why = "liquidated within 80 days of the as of date"
        yield case("phase_1", i, EARLY, e, why)
    for i in range(PER_OUTCOME):
        e = b.make(b.ieepa, b.day(*window)).model_copy(update={"reconciliation": True})
        if i % 2 == 0:
            e = e.model_copy(update={"liquidation_date": SUMMER + timedelta(days=rng.randint(10, 200))})
        else:
            e = _liquidated(e, SUMMER, 10, 75, rng)
        yield case(
            "phase_2", i, SUMMER, e, "flagged for reconciliation, none filed, within 80 days of liquidation"
        )
    for i in range(PER_OUTCOME):
        e = _liquidated(b.make(b.ieepa, b.day(*window)), AUTUMN, 90, 300, rng)
        yield case("phase_3", i, AUTUMN, e, "finally liquidated and the importer sued", sued=True)
    for i in range(PER_OUTCOME):
        e = _liquidated(b.make(b.ieepa, b.day(*window)), AUTUMN, 90, 300, rng)
        yield case(
            "waiting_on_court", i, AUTUMN, e, "finally liquidated, inside the class window, did not sue"
        )
    flaws: dict[Outcome, Callable[[int], tuple[Entry, str]]] = {
        "rejected_entry_type": lambda i: (
            b.make(b.ieepa, b.day(*window), kind=TYPES[i % 4]),
            f"entry type {TYPES[i % 4]}",
        ),
        "rejected_no_ieepa_line": lambda i: (
            b.make(b.other, b.day(*window)),
            "no duty paid under a line the refund covers",
        ),
        "rejected_open_protest": lambda i: (
            b.make(b.ieepa, b.day(*window)).model_copy(update={"protest": True}),
            "an open protest",
        ),
        "rejected_drawback": lambda i: (
            b.make(b.ieepa, b.day(*window)).model_copy(update={"drawback": True}),
            "a drawback claim",
        ),
        "rejected_reconciliation_filed": lambda i: (
            b.make(b.ieepa, b.day(*window)).model_copy(
                update={"reconciliation": True, "reconciliation_filed": True}
            ),
            "a reconciliation entry filed",
        ),
    }
    for outcome in REJECTIONS:
        for i in range(PER_OUTCOME):
            e, why = flaws[outcome](i)
            e = e.model_copy(update={"liquidation_date": EARLY + timedelta(days=rng.randint(10, 200))})
            yield case(outcome, i, EARLY, e, why)
    declared = date(2026, 4, 27)
    for outcome in PAYMENTS:
        for i in range(PER_OUTCOME):
            e = b.make(b.ieepa, b.day(date(2025, 6, 1), window[1]))
            e = e.model_copy(update={"liquidation_date": declared + timedelta(days=rng.randint(10, 200))})
            principal = world.ieepa_paid(e)
            paid = declared + timedelta(days=rng.randint(45, 75))
            due = world.interest(principal, e.entry_date, paid)
            n = e.number
            events: dict[Outcome, tuple[Event, ...]] = {
                "paid_in_full": (Event(kind="refund", entry=n, on=paid, principal=principal, interest=due),),
                "short": (
                    Event(
                        kind="refund",
                        entry=n,
                        on=paid,
                        principal=world.cents(principal * Decimal(str(rng.uniform(0.5, 0.95)))),
                        interest=due,
                    ),
                ),
                "missing_interest": (Event(kind="refund", entry=n, on=paid, principal=principal),),
                "rejected_payment": (
                    Event(kind="rejected_payment", entry=n, on=paid, principal=principal, interest=due),
                ),
                "not_yet_paid": (),
            }
            yield case(outcome, i, LATE, e, f"declared in phase 1 on {declared}", events=events[outcome])


def check(p: Planted) -> None:
    """The world must agree with the outcome a case was built for."""
    e = p.entry
    if p.outcome in REJECTIONS:
        got = world.blocked(e)
    elif p.outcome in ROUTES:
        got = world.route(e, p.as_of, p.sued)
    else:
        got = world.route(e, date(2026, 4, 27), p.sued)
        if got == "phase_1":
            got = p.outcome
    if got != p.outcome:
        raise ValueError(f"{p.id}: built for {p.outcome}, the world says {got}")


def planted(store: Store, book: Book, products: list[Product], rng: random.Random) -> list[Planted]:
    out = list(cases(Builder(store, book, products, rng)))
    for p in out:
        check(p)
    return out
