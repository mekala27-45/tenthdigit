"""The duty engine: for one line, origin, entry date, value and quantity, the base duty and each
additional measure, every figure citing the line version it came from.

Scope, stated up front and repeated on every result:

    the general rate        read from the line or, for a statistical suffix, from the nearest line
                            above it that carries one
    country measures        chapter 99 lines in force on the entry date whose text names the origin,
                            or any country, with a rate the parser reads, applied in full and ad
                            valorem on the customs value when no note sets their scope, or when a
                            footnote in the general column of the line points to them
    exceptions              a measure is not applied when it excepts a heading that applies to the
                            same goods; an exemption that names the origin leaves the measure open
    scope rules             a measure whose note has a cited scope rule in rules/scope is read by that
                            rule: applied to the origins the note names, inside its window of entry
                            dates, with each fact exemption the request does not state written down
                            as assumed, and left open when a list exemption lists the goods
    open measures           a line whose scope is set in a chapter 99 note, or that is left open by an
                            exemption naming the origin or by a measure that is itself open, is
                            reported as depends and kept out of the total. Depends amounts are not
                            summed, because some of them exclude others

Everything else is in docs/not-modeled.md and in the not_modeled list of every result. The engine
reads the schedule as stored. A court ruling or an agency notice that stops collection of a measure
the schedule still lists is outside it, and the reading field says so.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Literal
from weakref import WeakKeyDictionary

from pydantic import Field, field_validator
from tenthdigit_core.model import StrictModel
from tenthdigit_schedule.rates import parse
from tenthdigit_schedule.store import Store

from tenthdigit_duty.measures import Reading, fold, read
from tenthdigit_duty.scope import Book, Fact, MeasureScope, covers

CENT = Decimal("0.01")
MAX_ROUNDS = 12
NOT_MODELED = (
    "special program rates in the special column",
    "column 2 rates for the countries general note 3(b) names",
    "measures whose scope is a list of subheadings or goods in a chapter 99 note",
    "measures on named goods, such as steel, aluminum, copper, lumber and vehicles",
    "quotas and their in quota and over quota rates",
    "exclusions granted by notice outside the line text",
    "stacking rules outside the line text",
    "valuation, origin rules and merchandise processing and harbor fees",
    "court rulings and agency notices that stop collection of a measure the schedule still lists",
)
# Units a caller can give a quantity in, keyed by the unit a specific rate names.
UNIT_KEYS = {"each": "no.", "no.": "no.", "pf. liter": "pf.liter"}

Status = Literal["applied", "depends", "not applied"]


class NotInSchedule(LookupError):
    """The code has no line in force on the entry date."""


class DutyRequest(StrictModel):
    code: str = Field(pattern=r"^\d{4}(?:\.?\d{2}){1,3}$")
    origin: str = Field(min_length=2, max_length=60)
    entry_date: date
    value: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    quantities: dict[str, Decimal] = Field(default_factory=dict)
    facts: tuple[Fact, ...] = ()

    @field_validator("quantities")
    @classmethod
    def _positive(cls, v: dict[str, Decimal]) -> dict[str, Decimal]:
        if any(q < 0 for q in v.values()):
            raise ValueError("a quantity is never negative")
        return {k.strip().lower(): q for k, q in v.items()}


class Cited(StrictModel):
    code: str
    display: str
    release: str
    valid_from: date


class Base(StrictModel):
    line: Cited | None
    rate_text: str
    kind: str
    amount: Decimal | None
    working: str
    reason: str = ""


class Measure(StrictModel):
    line: Cited
    rate_text: str
    ad_valorem: Decimal
    amount: Decimal
    status: Status
    reason: str
    assumes: tuple[str, ...] = ()


class Duty(StrictModel):
    request: DutyRequest
    line: Cited
    base: Base
    measures: tuple[Measure, ...]
    pointers: tuple[str, ...]
    total: Decimal | None
    reading: str
    not_modeled: tuple[str, ...] = NOT_MODELED

    def applied(self) -> tuple[Measure, ...]:
        return tuple(m for m in self.measures if m.status == "applied")


def money(x: Decimal) -> Decimal:
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def percent(x: Decimal) -> str:
    return f"{(x * 100).normalize():f}%"


def cite(row: dict[str, Any]) -> Cited:
    return Cited(
        code=row["code"], display=row["display"], release=row["release"], valid_from=row["valid_from"]
    )


def rate_row(store: Store, code: str, as_of: date) -> dict[str, Any] | None:
    """The line itself, or the nearest line above it, that carries a general rate."""
    for prefix in dict.fromkeys([code, code[:8], code[:6], code[:4]]):
        row = store.line_as_of(prefix, as_of)
        if row and row["general"].strip():
            return row
    return None


def base_duty(row: dict[str, Any] | None, request: DutyRequest) -> Base:
    if row is None:
        return Base(
            line=None,
            rate_text="",
            kind="empty",
            amount=None,
            working="",
            reason="no general rate on the line or on any line above it",
        )
    rate = parse(row["general"])
    line = cite(row)
    value = request.value
    if rate.kind == "free":
        return Base(line=line, rate_text=rate.text, kind=rate.kind, amount=Decimal("0.00"), working="Free")
    if rate.kind == "ad_valorem" and rate.ad_valorem is not None:
        amount = money(value * rate.ad_valorem)
        return Base(
            line=line,
            rate_text=rate.text,
            kind=rate.kind,
            amount=amount,
            working=f"{value} x {percent(rate.ad_valorem)} = {amount}",
        )
    if rate.kind in ("specific", "compound") and rate.specific_cents is not None and rate.unit:
        key = UNIT_KEYS.get(rate.unit, rate.unit)
        quantity = request.quantities.get(key)
        if quantity is None:
            return Base(
                line=line,
                rate_text=rate.text,
                kind=rate.kind,
                amount=None,
                working="",
                reason=f"the rate is per {rate.unit} and no quantity in {key} was given",
            )
        specific = money(quantity * rate.specific_cents / 100)
        working = f"{quantity} {key} x {rate.specific_cents}¢ = {specific}"
        amount = specific
        if rate.kind == "compound" and rate.ad_valorem is not None:
            part = money(value * rate.ad_valorem)
            amount = specific + part
            working += f"; {value} x {percent(rate.ad_valorem)} = {part}; {specific} + {part} = {amount}"
        return Base(line=line, rate_text=rate.text, kind=rate.kind, amount=amount, working=working)
    return Base(
        line=line,
        rate_text=rate.text,
        kind=rate.kind,
        amount=None,
        working="",
        reason="the rate text is not one the parser reads, so no figure is taken from it",
    )


def pointers(rows: list[dict[str, Any]]) -> tuple[str, ...]:
    """Footnotes that point to a chapter 99 line, with the column they point from."""
    out: list[str] = []
    for row in rows:
        for note in json.loads(row.get("footnotes") or "[]"):
            text = str(note.get("value", ""))
            for code in re.findall(r"99\d{2}\.\d{2}\.\d{2}", text):
                columns = ", ".join(note.get("columns") or ["general"])
                out.append(f"{row['display']} points to {code} from the {columns} column")
    return tuple(dict.fromkeys(out))


def pointed(rows: list[dict[str, Any]]) -> dict[str, str]:
    """Chapter 99 lines that a footnote in the general column of the line, or of the line that carries
    its rate, points to, digits only, each with the display code of the line whose footnote it is."""
    out: dict[str, str] = {}
    for row in rows:
        for note in json.loads(row.get("footnotes") or "[]"):
            if "general" not in (note.get("columns") or ["general"]):
                continue
            for code in re.findall(r"99\d{2}\.\d{2}\.\d{2}", str(note.get("value", ""))):
                out.setdefault(code.replace(".", ""), row["display"])
    return out


@dataclass(frozen=True)
class Chapter:
    """The chapter 99 lines in force on one day, each read once and kept for every request that day."""

    by_code: dict[str, dict[str, Any]]
    rates: dict[str, Decimal]
    readings: dict[str, Reading]


_CHAPTERS: WeakKeyDictionary[Store, dict[date, Chapter]] = WeakKeyDictionary()


def chapter(store: Store, day: date) -> Chapter:
    held = _CHAPTERS.setdefault(store, {})
    if day not in held:
        lines = store.children("9903", day)
        in_force = [r["code"] for r in lines]
        rates: dict[str, Decimal] = {}
        readings: dict[str, Reading] = {}
        for row in lines:
            rate = parse(row["general"])
            if rate.kind == "additional" and rate.ad_valorem is not None:
                rates[row["code"]] = rate.ad_valorem
                readings[row["code"]] = read(row["code"], row["description"], in_force)
        held[day] = Chapter(by_code={r["code"]: r for r in lines}, rates=rates, readings=readings)
    return held[day]


@dataclass
class _Scoped:
    """What a scope rule settled for one measure: its status, reason and assumptions, and the
    headings it leaves out, which join the line's own exceptions."""

    status: Status
    reason: str
    assumes: tuple[str, ...]
    excepts: frozenset[str]


def _name(store_row: dict[str, Any] | None, dotted: str) -> str:
    return str(store_row["display"]) if store_row else dotted


def scoped(
    rule: MeasureScope,
    request: DutyRequest,
    rate: Decimal,
    by_code: dict[str, dict[str, Any]],
    book: Book,
) -> _Scoped | None:
    """Read one measure by its scope rule, or None when the rule does not decide it for this origin."""
    where = f"{rule.note} in {book.release}"
    excepts = frozenset(e.replace(".", "") for e in rule.except_lines)
    if rule.ends is not None and request.entry_date >= rule.ends:
        return _Scoped("not applied", f"{where} says it ended before {rule.ends}", (), excepts)
    if fold(request.origin) not in rule.origins:
        return None
    current = rule.ad_valorem() in (None, rate)
    if current and rule.entered_before is not None and request.entry_date >= rule.entered_before:
        reason = f"{where} covers entries before {rule.entered_before}"
        return _Scoped("not applied", reason, (), excepts)
    if current and rule.entered_from is not None and request.entry_date < rule.entered_from:
        reason = (
            f"{where} covers entries from {rule.entered_from}; the engine holds no earlier text of the note"
        )
        return _Scoped("depends", reason, (), excepts)
    assumes: list[str] = []
    if not current:
        assumes.append(f"the scope of this earlier version is read from {where}, which states another rate")
    if "personal use" in rule.quote:
        assumes.append("the goods are not for personal use in accompanied baggage")
    status: Status = "applied"
    reason = f"{where} applies it to all products of {' and '.join(o.title() for o in rule.origins)}"
    for e in sorted(excepts | set()):
        exemption = book.exemption(e)
        if exemption is None:
            continue
        shown = _name(by_code.get(e), exemption.line)
        if exemption.fact is not None:
            if exemption.fact in request.facts:
                return _Scoped(
                    "not applied", f"excepted because {shown} covers {exemption.says}", (), excepts
                )
            assumes.append(f"the goods are not {exemption.says} ({shown})")
        elif covers(exemption.codes(), request.code) and status == "applied":
            status = "depends"
            reason = f"applies unless {shown} applies; {exemption.note} lists this line"
    return _Scoped(status, reason, tuple(assumes), excepts)


def measures(
    store: Store,
    request: DutyRequest,
    footnoted: dict[str, str] | None = None,
    book: Book | None = None,
) -> list[Measure]:
    footnoted = footnoted or {}
    chapter_book = chapter(store, request.entry_date)
    by_code = chapter_book.by_code
    readings = {c: r for c, r in chapter_book.readings.items() if r.names(request.origin)}
    rates = {c: chapter_book.rates[c] for c in readings}
    exemptions = {c for c, r in rates.items() if r == 0 and not readings[c].terminated}
    status: dict[str, tuple[Status, str]] = {}
    excepts = {c: frozenset(r.excepts) for c, r in readings.items()}
    ruled: dict[str, _Scoped] = {}
    for code, reading in readings.items():
        if code in exemptions:
            continue
        rule = book.measure(code) if book is not None else None
        settled = scoped(rule, request, rates[code], by_code, book) if rule and book else None
        if reading.terminated:
            status[code] = ("not applied", "the line says the provision was terminated")
        elif code in footnoted:
            status[code] = ("applied", f"the footnote on {footnoted[code]} points to it")
        elif settled is not None:
            ruled[code] = settled
            excepts[code] = excepts[code] | settled.excepts
            status[code] = (settled.status, settled.reason)
        elif reading.enumerated:
            status[code] = ("depends", f"covers the subheadings {reading.note or 'a chapter 99 note'} lists")
        elif reading.note:
            status[code] = ("depends", f"its scope is set in {reading.note}, which the engine does not read")
        else:
            status[code] = ("applied", "")
        if status[code][0] == "applied" and code not in footnoted and code not in ruled:
            # A footnote on the line settles coverage; exclusions stay an assumption, as not modeled.
            for e in reading.excepts:
                if (
                    e in exemptions
                    and readings[e].names_specifically(request.origin)
                    and readings[e].note_only()
                ):
                    status[code] = ("depends", f"the exemption in {by_code[e]['display']} names this origin")
                    break
    candidates = [c for c, (s, _) in status.items() if s == "applied"]
    depends = {c for c, (s, _) in status.items() if s == "depends"}
    applied = set(candidates)
    for _ in range(MAX_ROUNDS):
        nxt = {c for c in candidates if not excepts[c] & applied}
        if nxt == applied:
            break
        applied = nxt
    else:
        for c in candidates:
            status[c] = ("depends", "the exceptions between measures do not settle")
        applied = set()
    out: list[Measure] = []
    for code, (state, reason) in sorted(status.items()):
        reading = readings[code]
        ruled_exempt = {e for e in excepts[code] if book is not None and book.exemption(e) is not None}
        if state == "applied" and code not in applied:
            blocker = sorted(excepts[code] & applied)[0]
            state, reason = "not applied", f"excepted because {by_code[blocker]['display']} applies"
        elif state == "applied" and (excepts[code] - ruled_exempt) & depends:
            other = sorted((excepts[code] - ruled_exempt) & depends)[0]
            state, reason = "depends", f"applies unless {by_code[other]['display']} applies"
        assumes: tuple[str, ...] = ()
        if state != "not applied":
            if code in ruled:
                assumes = ruled[code].assumes
            else:
                if reading.exceptions:
                    assumes += (f"none of the line's exceptions covers the goods: {reading.exceptions}",)
                if reading.conditions:
                    assumes += (f"the conditions after the origin hold: {reading.conditions}",)
        out.append(
            Measure(
                line=cite(by_code[code]),
                rate_text=by_code[code]["general"],
                ad_valorem=rates[code],
                amount=money(request.value * rates[code]),
                status=state,
                reason=reason,
                assumes=assumes,
            )
        )
    return out


def assess(store: Store, request: DutyRequest, book: Book | None = None) -> Duty:
    code = request.code.replace(".", "")
    row = store.line_as_of(code, request.entry_date)
    if row is None:
        raise NotInSchedule(f"{request.code} has no line in force on {request.entry_date}")
    rated = rate_row(store, code, request.entry_date)
    base = base_duty(rated, request)
    found = measures(store, request, pointed([r for r in (row, rated) if r is not None]), book)
    applied = sum((m.amount for m in found if m.status == "applied"), Decimal("0.00"))
    total = None if base.amount is None else base.amount + applied
    return Duty(
        request=request,
        line=cite(row),
        base=base,
        measures=tuple(found),
        pointers=pointers([r for r in (row, rated) if r is not None]),
        total=total,
        reading=(
            f"the stored schedule as of {request.entry_date}; a measure the schedule lists is read as "
            "in force, and anything that stops its collection outside the schedule is not modeled"
        ),
    )
