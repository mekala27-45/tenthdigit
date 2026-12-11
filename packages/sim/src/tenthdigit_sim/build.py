"""Build the simulated importer from one seed: catalog, entries and events.

The catalog is drawn from schedule lines of the six goods families that are in force from the first
entry date to the as of date. SPEC section 14 asks for a held out slice of Track A train; that slice
waits on the ATLAS files, so this catalog is provisional and says so. Rates come from the duty
engine on the stored schedule as of each entry date, with the cited scope rules loaded.
"""

from __future__ import annotations

import json
import random
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from tenthdigit_duty import DutyRequest, assess
from tenthdigit_duty.scope import Book, Fact
from tenthdigit_schedule.store import Store

from tenthdigit_sim import world
from tenthdigit_sim.model import Entry, EntryLine, Event, MeasureDuty, Product

FIRST_ENTRY = date(2025, 2, 3)
FILER = "Z9Z"
ORIGINS = (("China", 35), ("Vietnam", 20), ("Mexico", 15), ("India", 10), ("Canada", 10), ("Italy", 10))
PRICES = {
    "ceramic-tableware": (2, 40),
    "glassware": (1, 25),
    "home-textiles": (5, 80),
    "household-plastics-and-steel": (2, 30),
    "lamps-and-lighting": (15, 200),
    "seating-and-furniture": (40, 600),
}
TYPES = (("01", 90), ("11", 5), ("06", 3), ("23", 1), ("47", 1))
LIQUIDATES_AFTER = (300, 330)
DECLARED = (date(2026, 4, 27), date(2026, 7, 6))
PAID_AFTER = (45, 75)


@dataclass(frozen=True)
class Settings:
    seed: int
    as_of: date
    products: int = 300
    entries: int = 480


def pick[T](rng: random.Random, weighted: Iterable[tuple[T, int]]) -> T:
    items = list(weighted)
    return rng.choices([i for i, _ in items], weights=[w for _, w in items])[0]


def plain(path: list[str]) -> str:
    parts = [p.rstrip(":").strip() for p in path]
    return "; ".join(p[0].lower() + p[1:] for p in parts if p)


def catalog(store: Store, families: dict[str, list[str]], s: Settings, rng: random.Random) -> list[Product]:
    """Products spread evenly over the families, each on a line in force for the whole window."""
    pools: dict[str, list[dict[str, object]]] = {}
    for family in sorted(families):
        rows = [
            r
            for h in families[family]
            for r in store.children(h, s.as_of)
            if len(str(r["code"])) == 10 and store.line_as_of(str(r["code"]), FIRST_ENTRY) is not None
        ]
        pools[family] = sorted(rows, key=lambda r: str(r["code"]))
    names = sorted(pools)
    suppliers: dict[str, int] = {}
    out: list[Product] = []
    for n in range(s.products):
        family = names[n % len(names)]
        row = rng.choice(pools[family])
        origin = pick(rng, ORIGINS)
        suppliers[origin] = suppliers.get(origin, 0) + 1
        low, high = PRICES[family]
        facts: tuple[Fact, ...] = ("usmca",) if origin in ("Mexico", "Canada") and rng.random() < 0.4 else ()
        path = json.loads(str(row["path"]))
        out.append(
            Product(
                id=f"P{n + 1:03d}",
                family=family,
                code=str(row["display"]),
                name=f"{family.replace('-', ' ').capitalize()} item {n + 1:03d}",
                description=plain(path),
                supplier=f"Supplier {origin[:3].upper()}-{(suppliers[origin] - 1) % 8 + 1:02d}",
                origin=origin,
                unit_price=world.cents(Decimal(str(rng.uniform(low, high)))),
                yearly_units=rng.randrange(500, 20000, 50),
                facts=facts,
            )
        )
    return out


def priced(store: Store, book: Book, product: Product, units: int, day: date) -> EntryLine | None:
    value = world.cents(product.unit_price * units)
    request = DutyRequest(
        code=product.code, origin=product.origin, entry_date=day, value=value, facts=product.facts
    )
    duty = assess(store, request, book)
    if duty.base.amount is None or duty.base.line is None:
        return None
    measures = []
    for m in duty.measures:
        if m.status == "not applied":
            continue
        collected = not (world.is_ieepa(m.line.display) and day >= world.COLLECTION_ENDS)
        paid = m.amount if m.status == "applied" and collected else Decimal("0")
        measures.append(
            MeasureDuty(
                line=m.line.display,
                release=m.line.release,
                rate=m.rate_text,
                status=m.status,
                amount=m.amount,
                deposited=paid,
            )
        )
    return EntryLine(
        product=product.id,
        code=product.code,
        origin=product.origin,
        units=units,
        value=value,
        base_line=duty.base.line.display,
        base_release=duty.base.line.release,
        base_rate=duty.base.rate_text,
        base=duty.base.amount,
        measures=tuple(measures),
    )


def number(prefix: str, n: int, rng: random.Random) -> str:
    """Eleven characters: a filer code, seven digits and a last digit from the seed, not a check digit."""
    return f"{prefix}{n:07d}{rng.randrange(10)}"


def entry(
    store: Store,
    book: Book,
    products: list[Product],
    n: int,
    day: date,
    rng: random.Random,
    prefix: str = FILER,
    kind: str | None = None,
) -> Entry | None:
    lines = []
    for product in products:
        units = max(1, product.yearly_units // rng.randrange(8, 16))
        line = priced(store, book, product, units, day)
        if line is not None:
            lines.append(line)
    if not lines:
        return None
    return Entry(
        number=number(prefix, n, rng),
        type=kind or pick(rng, TYPES),
        entry_date=day,
        origin=products[0].origin,
        lines=tuple(lines),
        liquidation_date=day + timedelta(days=rng.randint(*LIQUIDATES_AFTER)),
    )


def entries(
    store: Store, book: Book, products: list[Product], s: Settings, rng: random.Random
) -> list[Entry]:
    by_origin: dict[str, list[Product]] = {}
    for p in products:
        by_origin.setdefault(p.origin, []).append(p)
    span = (s.as_of - FIRST_ENTRY).days
    days = sorted(FIRST_ENTRY + timedelta(days=rng.randrange(span + 1)) for _ in range(s.entries))
    out: list[Entry] = []
    for i, day in enumerate(days):
        origin = pick(rng, ORIGINS)
        chosen = rng.sample(by_origin[origin], k=min(len(by_origin[origin]), rng.randint(1, 4)))
        e = entry(store, book, chosen, i + 1, day, rng)
        if e is None:
            continue
        flags = {
            "reconciliation": rng.random() < 0.06,
            "protest": e.liquidated(s.as_of) and rng.random() < 0.03,
            "drawback": rng.random() < 0.03,
        }
        flags["reconciliation_filed"] = flags["reconciliation"] and rng.random() < 0.4
        out.append(e.model_copy(update=flags))
    return out


def events(book: list[Entry], s: Settings, rng: random.Random) -> list[Event]:
    """Liquidations, then refunds the agency pays on what the importer declared in each phase."""
    out = [
        Event(kind="liquidation", entry=e.number, on=e.liquidation_date)
        for e in book
        if e.liquidated(s.as_of)
    ]
    refunded: set[str] = set()
    for declared, phase in zip(DECLARED, ("phase_1", "phase_2"), strict=True):
        for e in book:
            if e.number in refunded or world.route(e, declared, sued=False) != phase:
                continue
            refunded.add(e.number)
            paid = declared + timedelta(days=rng.randint(*PAID_AFTER))
            if paid > s.as_of:
                continue
            principal = world.ieepa_paid(e)
            due = world.interest(principal, e.entry_date, paid)
            roll = rng.random()
            if roll < 0.04:
                out.append(
                    Event(kind="rejected_payment", entry=e.number, on=paid, principal=principal, interest=due)
                )
            elif roll < 0.08:
                short = world.cents(principal * Decimal(str(rng.uniform(0.5, 0.95))))
                out.append(Event(kind="refund", entry=e.number, on=paid, principal=short, interest=due))
            elif roll < 0.12:
                out.append(Event(kind="refund", entry=e.number, on=paid, principal=principal))
            else:
                out.append(Event(kind="refund", entry=e.number, on=paid, principal=principal, interest=due))
    return sorted(out, key=lambda ev: (ev.on, ev.entry, ev.kind))
