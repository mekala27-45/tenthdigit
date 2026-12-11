"""One watch run over a pair of releases: diff, map to the catalog, reprice, write the brief.

The duty engine prices every catalog product the day before the new release starts and on the day it
starts, so the only thing that moves between the two readings is what took effect that day. A product
is in the brief when its total or its measures differ. Each one names the lines on its path that
changed, the measures that changed, and the relevant notices published in the window that name its
heading or a chapter 99 heading. Those notices are candidates for the cause, not a finding.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import date, timedelta
from decimal import Decimal
from typing import Any, Literal

from tenthdigit_duty import DutyRequest, assess
from tenthdigit_duty.engine import Duty
from tenthdigit_duty.scope import Book
from tenthdigit_schedule.store import Store
from tenthdigit_sim.model import Product

from tenthdigit_watch import scout
from tenthdigit_watch.model import Brief, Handoff, Impact, LineChange, MeasureChange, Note, Notice, Ranked

FIELDS = ("description", "general", "special", "other", "footnotes")
SHOWN = 40


def digits(code: str) -> str:
    return code.replace(".", "")


def path(code: str) -> tuple[str, ...]:
    d = digits(code)
    return tuple(d[:n] for n in (4, 6, 8, 10))


def line_change(row: dict[str, Any]) -> LineChange:
    what = tuple(f for f in FIELDS if row.get(f"{f}_before") != row.get(f"{f}_after"))
    return LineChange(
        code=row["code"],
        display=row["display"],
        change=row["change"],
        general_before=row.get("general_before"),
        general_after=row.get("general_after"),
        what=what if row["change"] == "changed" else (),
    )


def price(store: Store, product: Product, day: date, book: Book | None) -> Duty:
    request = DutyRequest(
        code=product.code,
        origin=product.origin,
        entry_date=day,
        value=product.unit_price * product.yearly_units,
        facts=product.facts,
    )
    return assess(store, request, book)


def measure_changes(before: Duty, after: Duty) -> tuple[MeasureChange, ...]:
    def by_line(d: Duty) -> dict[str, tuple[str, str]]:
        return {m.line.display: (f"{m.rate_text}, {m.status}, {m.amount}", m.status) for m in d.measures}

    b, a = by_line(before), by_line(after)
    out: list[MeasureChange] = []
    for line in sorted(set(b) | set(a)):
        was, now = b.get(line), a.get(line)
        if was == now:
            continue
        kind: Literal["added", "removed", "changed"] = (
            "removed" if now is None else "added" if was is None else "changed"
        )
        out.append(
            MeasureChange(
                line=line,
                change=kind,
                before=was[0] if was else None,
                after=now[0] if now else None,
                before_status=was[1] if was else None,
                after_status=now[1] if now else None,
            )
        )
    return tuple(out)


def headings(catalog: Iterable[Product]) -> tuple[str, ...]:
    return tuple(sorted({digits(p.code)[:4] for p in catalog}))


def dollars(x: Decimal) -> str:
    sign = "minus " if x < 0 else ""
    return f"{sign}{abs(x):,.2f} dollars"


def summary(impacts: Sequence[Impact]) -> list[str]:
    """One line per chapter 99 measure that changed: what it read before and after, for how many."""
    seen: dict[tuple[str, str, str, str], int] = {}
    for i in impacts:
        for m in i.measures:
            key = (m.line, m.change, m.before_status or "absent", m.after_status or "absent")
            seen[key] = seen.get(key, 0) + 1
    return [
        f"{line}: {change}, {was} before and {now} after, on {n} product{'' if n == 1 else 's'}"
        for (line, change, was, now), n in sorted(seen.items())
    ]


def write(
    brief: dict[str, Any], impacts: Sequence[Impact], ranked: Sequence[Ranked], notes: Sequence[Note]
) -> str:
    head = (
        f"Release {brief['release']} starts {brief['valid_from']}, after {brief['previous']}. "
        f"{brief['lines_changed']} lines changed, {brief['chapter99_changed']} of them in chapter 99, "
        f"{brief['catalog_lines_changed']} on the path of a catalog product."
    )
    if brief["quiet"]:
        return (
            f"Quiet: {brief['release']} changes nothing for the catalog, "
            "and no relevant notice or note is new."
        )
    lines = [head, ""]
    if impacts:
        priced = len(impacts) - brief["not_priced"]
        lines.append(
            f"{len(impacts)} simulated products change. "
            + (
                f"The {priced} with a dollar figure move {dollars(brief['yearly_effect'])} a year in total. "
                if priced
                else ""
            )
            + (
                f"{brief['not_priced']} carry a changed measure that depends on facts the engine does not "
                "hold, so no dollar figure is given for them."
                if brief["not_priced"]
                else ""
            )
        )
        lines += ["", "Measures that changed:"]
        lines += [f"- {m}" for m in summary(impacts)]
        lines.append("")
        for i in impacts[:SHOWN]:
            effect = (
                f"{dollars(i.yearly_effect)} a year"
                if i.yearly_effect is not None
                else "no dollar figure, a changed measure depends on facts"
            )
            cause = ", ".join([c.display for c in i.lines] + [m.line for m in i.measures]) or "no line named"
            lines.append(f"- {i.product} {i.name} ({i.code}, {i.origin}): {effect}. Changed: {cause}.")
        if len(impacts) > SHOWN:
            lines.append(f"- and {len(impacts) - SHOWN} more, each in the brief file.")
    else:
        lines.append("No catalog product changes price.")
    if ranked:
        lines += ["", "Relevant notices in the window, candidates for the cause:"]
        lines += [
            f"- {r.notice.document_number}, {r.notice.publication_date}: {r.notice.title}" for r in ranked
        ]
    if notes:
        lines += ["", "Notes in the window:"]
        lines += [f"- {n.date} {n.kind}: {n.text} ({n.citation})" for n in notes]
    lines += ["", "The catalog is simulated. A person reviews and merges; the watch never merges."]
    return "\n".join(lines)


def run(
    store: Store,
    catalog: Sequence[Product],
    book: Book | None,
    previous: str,
    release: str,
    notices: Iterable[Notice] = (),
    notes: Iterable[Note] = (),
) -> Brief:
    releases = {r["release"]: r for r in store.releases()}
    if previous not in releases or release not in releases:
        raise ValueError(f"the store does not hold {previous} and {release}")
    start_prev: date = releases[previous]["valid_from"]
    start: date = releases[release]["valid_from"]
    if previous == release or start < start_prev:
        raise ValueError(f"{release} does not come after {previous}")
    diff = store.diff(previous, release)
    by_code = {r["code"]: r for r in diff}
    on_path = {c for p in catalog for c in path(p.code)}
    ranked = scout.relevant(notices, headings(catalog), start_prev, start)
    day_before = start - timedelta(days=1)
    impacts: list[Impact] = []
    for p in catalog:
        before, after = price(store, p, day_before, book), price(store, p, start, book)
        measures = measure_changes(before, after)
        if before.total == after.total and not measures:
            continue
        lines = tuple(line_change(by_code[c]) for c in path(p.code) if c in by_code)
        changed_99 = {m.line for m in measures}
        cited = tuple(
            r.notice.document_number
            for r in ranked
            if digits(p.code)[:4] in r.headings
            or any(m == n or m.startswith(f"{n}.") for m in changed_99 for n in r.measures)
        )
        open_ = any("depends" in (m.before_status, m.after_status) for m in measures)
        priced = before.total is not None and after.total is not None and not open_
        effect = (
            after.total - before.total
            if priced and after.total is not None and before.total is not None
            else None
        )
        impacts.append(
            Impact(
                product=p.id,
                name=p.name,
                code=p.code,
                origin=p.origin,
                yearly_value=p.unit_price * p.yearly_units,
                duty_before=before.total,
                duty_after=after.total,
                yearly_effect=effect,
                lines=lines,
                measures=measures,
                notices=cited,
            )
        )
    window_notes = tuple(n for n in notes if start_prev < n.date <= start)
    total = sum((i.yearly_effect for i in impacts if i.yearly_effect is not None), Decimal("0"))
    facts: dict[str, Any] = {
        "release": release,
        "previous": previous,
        "valid_from": start,
        "lines_changed": len(diff),
        "chapter99_changed": sum(r["code"].startswith("99") for r in diff),
        "catalog_lines_changed": len(on_path.intersection(by_code)),
        "yearly_effect": total,
        "not_priced": sum(i.yearly_effect is None for i in impacts),
        "quiet": not impacts and not ranked and not window_notes,
    }
    handoff = tuple(
        Handoff(product=i.product, code=i.code, release=release, reason="its duty changed with this release")
        for i in impacts
    )
    return Brief(
        **facts,
        products_priced=len(catalog),
        impacts=tuple(impacts),
        notices=ranked,
        notes=window_notes,
        handoff=handoff,
        text=write(facts, impacts, ranked, window_notes),
    )
