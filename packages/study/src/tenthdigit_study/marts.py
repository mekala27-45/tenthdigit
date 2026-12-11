"""Turn the stored Census tables into the inputs of the three questions.

A cell is one line, one origin and one month. Census answers rows for single countries and rows for
totals and groups of countries; only single countries are cells. A single country has a four digit
code that does not start with zero. The total row and every group row are dropped and counted.

Statutory rates come from the duty engine, read as of the first day of each month for the line and
the origin name Census gives. A month before the first stored release has no statutory rate. A cell
whose rate the engine does not give, a specific rate with no quantity in its unit for example, has
none either. Both are counted, never filled.

Every count of what was dropped goes into the result, so a report can say it.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path

import numpy as np
from tenthdigit_duty.engine import DutyRequest, NotInSchedule, assess
from tenthdigit_schedule.store import Store

from tenthdigit_study.census import FIELDS, LINE, rows
from tenthdigit_study.estimators import Array, Ints

COUNTRY = re.compile(r"[1-9]\d{3}")
MONTH = re.compile(r"\d{4}-\d{2}")
EVENT = 0.05
STEADY = 0.01

Rate = Callable[[str, str, date, float, float, str], tuple[float | None, int]]


@dataclass(frozen=True)
class Cell:
    line: str
    family: str
    origin: str
    month: str
    general: float
    consumption: float
    dutiable: float
    duty: float
    quantity: float
    unit: str


@dataclass
class Read:
    cells: list[Cell]
    dropped: Counter[str] = field(default_factory=Counter)


def _number(text: str) -> float | None:
    try:
        x = float(text)
    except (TypeError, ValueError):
        return None
    return x if x >= 0 else None


def families(path: Path) -> dict[str, str]:
    """Each line of the study and the family it belongs to."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return {code: family for family, codes in data["families"].items() for code in codes}


def read(folder: Path, family_of: dict[str, str]) -> Read:
    """The cells of every stored table. Rows that are not one country, and rows with a value that is
    missing or not a number, are dropped and counted by reason."""
    out = Read(cells=[])
    for code in sorted(family_of):
        if not LINE.fullmatch(code):
            raise ValueError("a line is ten digits")
        stored = folder / f"census-{code}.json"
        if not stored.exists():
            out.dropped["line not fetched"] += 1
            continue
        for r in rows(stored.read_bytes()):
            country = str(r.get("CTY_CODE", ""))
            if not COUNTRY.fullmatch(country):
                out.dropped["total or group row"] += 1
                continue
            month = str(r.get("time", ""))
            if not MONTH.fullmatch(month):
                out.dropped["month not read"] += 1
                continue
            values = {k: _number(str(r.get(v, ""))) for k, v in FIELDS.items()}
            if any(v is None for v in values.values()):
                out.dropped["value missing"] += 1
                continue
            out.cells.append(
                Cell(
                    line=code,
                    family=family_of[code],
                    origin=str(r.get("CTY_NAME", "")).strip(),
                    month=month,
                    general=values["general_value"] or 0.0,
                    consumption=values["consumption_value"] or 0.0,
                    dutiable=values["dutiable_value"] or 0.0,
                    duty=values["calculated_duty"] or 0.0,
                    quantity=values["first_quantity"] or 0.0,
                    unit=str(r.get("UNIT_QY1", "")).strip(),
                )
            )
    return out


def traded(found: Read) -> Read:
    """Drop the lines with zero value in every month, and count them, as the plan says."""
    totals: dict[str, float] = {}
    for c in found.cells:
        totals[c.line] = totals.get(c.line, 0.0) + c.general
    zero = {line for line in {c.line for c in found.cells} if totals[line] == 0}
    dropped = Counter(found.dropped)
    if zero:
        dropped["line with zero value in every month"] += len(zero)
    return Read(cells=[c for c in found.cells if c.line not in zero], dropped=dropped)


def first_day(month: str) -> date:
    year, m = month.split("-")
    return date(int(year), int(m), 1)


def quantities(unit: str, quantity: float) -> dict[str, Decimal]:
    """The quantity under the spellings the schedule uses for a unit: Census writes NO and KG, the
    schedule writes no. and kg. A rate in another unit finds no quantity and gives no figure."""
    key = unit.strip().lower().rstrip(".")
    if not key or key == "x":
        return {}
    q = Decimal(str(round(quantity, 3)))
    return {key: q, f"{key}.": q}


def engine(store: Store) -> Rate:
    """The statutory rate of a cell from the duty engine: the total over the value, and the number
    of measures the engine leaves open for the origin. None when the engine gives no total."""

    def rate(
        line: str, origin: str, day: date, value: float, quantity: float, unit: str
    ) -> tuple[float | None, int]:
        if value <= 0 or not origin:
            return None, 0
        request = DutyRequest(
            code=line,
            origin=origin[:60],
            entry_date=day,
            value=Decimal(str(round(value, 2))),
            quantities=quantities(unit, quantity),
        )
        try:
            duty = assess(store, request)
        except NotInSchedule:
            return None, 0
        open_ = sum(1 for m in duty.measures if m.status == "depends")
        if duty.total is None:
            return None, open_
        return float(duty.total / request.value), open_

    return rate


@dataclass(frozen=True)
class Rated:
    statutory: Array
    open_measures: Ints
    dropped: Counter[str]


def statutory(cells: list[Cell], rate: Rate, first: date) -> Rated:
    """The statutory rate of each cell, or nan. first is the first day the stored schedule covers."""
    out = np.full(len(cells), np.nan)
    opened = np.zeros(len(cells), dtype=np.int64)
    dropped: Counter[str] = Counter()
    for i, c in enumerate(cells):
        day = first_day(c.month)
        if day < first:
            dropped["month before the first stored release"] += 1
            continue
        value = c.consumption if c.consumption > 0 else c.general
        found, open_ = rate(c.line, c.origin, day, value, c.quantity, c.unit)
        opened[i] = open_
        if found is None:
            dropped["no statutory rate from the engine"] += 1
            continue
        out[i] = found
    return Rated(statutory=out, open_measures=opened, dropped=dropped)


# Question one


@dataclass(frozen=True)
class GapInput:
    unit: Ints
    value: Array
    duty: Array
    statutory: Array
    families: tuple[str, ...]
    months: tuple[str, ...]
    dropped: Counter[str]


def gap_input(cells: list[Cell], rated: Rated, *, weight: str = "dutiable") -> GapInput:
    """The cells with a statutory rate and a positive weight. weight is dutiable, or consumption for
    the check the plan names. A unit is one line and one origin."""
    if weight not in ("dutiable", "consumption"):
        raise ValueError("the weight is dutiable or consumption value")
    keep = [
        i
        for i, c in enumerate(cells)
        if np.isfinite(rated.statutory[i]) and getattr(c, weight) > 0 and c.dutiable > 0
    ]
    dropped: Counter[str] = Counter()
    rated_cells = int(np.sum(np.isfinite(rated.statutory)))
    dropped["no statutory rate"] = len(cells) - rated_cells
    dropped[f"no {weight} or dutiable value"] = rated_cells - len(keep)
    units: dict[tuple[str, str], int] = {}
    ids = [units.setdefault((cells[i].line, cells[i].origin), len(units)) for i in keep]
    # The effective rate is calculated duty over dutiable value in both cases. The check moves only
    # the weight, so the duty is rescaled to keep the rate.
    value = np.array([getattr(cells[i], weight) for i in keep], dtype=np.float64)
    effective = np.array([cells[i].duty / cells[i].dutiable for i in keep], dtype=np.float64)
    return GapInput(
        unit=np.array(ids, dtype=np.int64),
        value=value,
        duty=effective * value,
        statutory=rated.statutory[keep],
        families=tuple(cells[i].family for i in keep),
        months=tuple(cells[i].month for i in keep),
        dropped=+dropped,
    )


# Question two


@dataclass(frozen=True)
class PanelInput:
    y: Array
    event: Array
    units: tuple[tuple[str, str], ...]
    months: tuple[str, ...]
    dropped: Counter[str]


def panel_input(cells: list[Cell], rated: Rated) -> PanelInput:
    """A balanced panel of log quantity over the months with a statutory rate. A unit enters when it
    has a positive quantity and a rate in every month. Its event is the first month the rate moves
    by at least five points from the month before; a comparison unit moves by less than one point
    over the window. Units in between are dropped and counted."""
    rated_months = sorted({c.month for i, c in enumerate(cells) if np.isfinite(rated.statutory[i])})
    index = {m: j for j, m in enumerate(rated_months)}
    by_unit: dict[tuple[str, str], dict[str, tuple[float, float]]] = {}
    for i, c in enumerate(cells):
        if c.month in index:
            by_unit.setdefault((c.line, c.origin), {})[c.month] = (c.quantity, float(rated.statutory[i]))
    dropped: Counter[str] = Counter()
    ys, events, kept = [], [], []
    for unit in sorted(by_unit):
        seen = by_unit[unit]
        if len(seen) < len(rated_months) or any(q <= 0 or not np.isfinite(r) for q, r in seen.values()):
            dropped["unit not in every month with a quantity and a rate"] += 1
            continue
        q = np.array([seen[m][0] for m in rated_months])
        r = np.array([seen[m][1] for m in rated_months])
        # Rounded, so a move from 0.10 to 0.15 counts as five points in floating point.
        steps = np.round(np.abs(np.diff(r)), 9)
        moved = np.flatnonzero(steps >= EVENT)
        if moved.size:
            events.append(float(moved[0] + 1))
        elif round(float(r.max() - r.min()), 9) < STEADY:
            events.append(np.nan)
        else:
            dropped["unit whose rate moved between one and five points"] += 1
            continue
        ys.append(np.log(q))
        kept.append(unit)
    y = np.array(ys, dtype=np.float64).reshape(len(ys), len(rated_months))
    return PanelInput(
        y=y,
        event=np.array(events, dtype=np.float64),
        units=tuple(kept),
        months=tuple(rated_months),
        dropped=dropped,
    )


# Question three


@dataclass(frozen=True)
class FamilyShares:
    family: str
    lines: tuple[str, ...]
    origins: tuple[str, ...]
    before: Array
    after: Array


def latest_year(months: list[str]) -> list[str]:
    return sorted(set(months))[-12:]


def share_input(cells: list[Cell]) -> list[FamilyShares]:
    """For each family, general import value by line and origin in calendar 2023 and in the latest
    twelve months. A line with no value in either period is left out of that family."""
    after_months = set(latest_year([c.month for c in cells]))
    out = []
    for family in sorted({c.family for c in cells}):
        mine = [c for c in cells if c.family == family]
        lines = sorted({c.line for c in mine})
        origins = sorted({c.origin for c in mine})
        li, oi = {x: i for i, x in enumerate(lines)}, {x: i for i, x in enumerate(origins)}
        before = np.zeros((len(lines), len(origins)))
        after = np.zeros((len(lines), len(origins)))
        for c in mine:
            if c.month.startswith("2023-"):
                before[li[c.line], oi[c.origin]] += c.general
            if c.month in after_months:
                after[li[c.line], oi[c.origin]] += c.general
        both = (before.sum(axis=1) > 0) & (after.sum(axis=1) > 0)
        out.append(
            FamilyShares(
                family=family,
                lines=tuple(x for x, k in zip(lines, both, strict=True) if k),
                origins=tuple(origins),
                before=before[both],
                after=after[both],
            )
        )
    return out


# The stored mart: every cell with its statutory rate, so the analyses never call the engine again.

COLUMNS = ("line", "family", "origin", "month", "unit")
NUMBERS = ("general", "consumption", "dutiable", "duty", "quantity")


def save(cells: list[Cell], rated: Rated, path: Path) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq

    data: dict[str, object] = {k: [getattr(c, k) for c in cells] for k in (*COLUMNS, *NUMBERS)}
    data["statutory"] = rated.statutory.tolist()
    data["open_measures"] = rated.open_measures.tolist()
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.table(data), path)


def load(path: Path) -> tuple[list[Cell], Rated]:
    import pyarrow.parquet as pq

    table = pq.read_table(path).to_pydict()
    cells = [Cell(**{k: table[k][i] for k in (*COLUMNS, *NUMBERS)}) for i in range(len(table["line"]))]
    rated = Rated(
        statutory=np.array(table["statutory"], dtype=np.float64),
        open_measures=np.array(table["open_measures"], dtype=np.int64),
        dropped=Counter(),
    )
    return cells, rated
