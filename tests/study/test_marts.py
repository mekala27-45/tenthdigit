"""The study marts, on Census tables made up for the tests.

Every table here is synthetic: the lines come from the small synthetic schedule of the duty tests,
Westmark is not a place, and no value or quantity is a real trade statistic."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pytest
from tenthdigit_schedule.store import Store
from tenthdigit_study import estimators as est
from tenthdigit_study import marts

from tests.duty.schedule import built

HEADER = [
    "CTY_CODE",
    "CTY_NAME",
    "UNIT_QY1",
    "GEN_VAL_MO",
    "CON_VAL_MO",
    "DUT_VAL_MO",
    "CAL_DUT_MO",
    "GEN_QY1_MO",
    "time",
]
PLATES, TUMBLERS, STEEL = "6911101000", "7013371000", "7323930080"


def table(folder: Path, code: str, body: list[list[str]]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"census-{code}.json").write_text(json.dumps([HEADER, *body]), encoding="utf-8")


def cell(line: str, origin: str, month: str, **kw: float) -> marts.Cell:
    base = {"general": 100.0, "consumption": 100.0, "dutiable": 100.0, "duty": 10.0, "quantity": 5.0}
    base.update(kw)
    return marts.Cell(line=line, family="f", origin=origin, month=month, unit="NO", **base)


@pytest.fixture(scope="module")
def schedule(tmp_path_factory: pytest.TempPathFactory) -> Store:
    return built(tmp_path_factory.mktemp("schedule"))


def test_only_single_countries_with_every_value_become_cells(tmp_path: Path) -> None:
    table(
        tmp_path,
        PLATES,
        [
            ["5700", "CHINA", "NO", "1000", "1000", "1000", "475", "50", "2025-03"],
            ["-", "TOTAL FOR ALL COUNTRIES", "NO", "1000", "1000", "1000", "475", "50", "2025-03"],
            ["0003", "EUROPEAN UNION", "NO", "0", "0", "0", "0", "0", "2025-03"],
            ["1XXX", "NORTH AMERICA", "NO", "0", "0", "0", "0", "0", "2025-03"],
            ["5800", "WESTMARK", "NO", "800", "800", "", "0", "40", "2025-03"],
            ["5800", "WESTMARK", "NO", "800", "800", "800", "360", "40", "March"],
        ],
    )
    found = marts.read(tmp_path, {PLATES: "tableware", TUMBLERS: "glass"})
    assert [(c.origin, c.month, c.duty) for c in found.cells] == [("CHINA", "2025-03", 475.0)]
    assert found.dropped == {
        "total or group row": 3,
        "value missing": 1,
        "month not read": 1,
        "line not fetched": 1,
    }


def test_a_line_with_no_value_in_any_month_is_dropped_and_counted() -> None:
    found = marts.Read(cells=[cell(PLATES, "CHINA", "2025-01"), cell(STEEL, "CHINA", "2025-01", general=0.0)])
    kept = marts.traded(found)
    assert {c.line for c in kept.cells} == {PLATES}
    assert kept.dropped["line with zero value in every month"] == 1


def test_the_engine_gives_the_worked_rate_for_a_census_origin_name(schedule: Store) -> None:
    rate = marts.engine(schedule)
    assert rate(PLATES, "CHINA", date(2025, 3, 1), 1000.0, 50.0, "NO") == (pytest.approx(0.475), 1)
    assert rate(PLATES, "CHINA", date(2025, 7, 1), 1000.0, 50.0, "NO")[0] == pytest.approx(0.425)
    assert rate(PLATES, "WESTMARK", date(2025, 3, 1), 800.0, 40.0, "NO")[0] == pytest.approx(0.45)


def test_a_specific_rate_reads_the_census_quantity_only_in_its_own_unit(schedule: Store) -> None:
    rate = marts.engine(schedule)
    each, _ = rate(TUMBLERS, "WESTMARK", date(2025, 3, 1), 1000.0, 200.0, "NO")
    # 200 tumblers at 3 cents is 6.00; 7.6 percent of 1000 is 76.00. The measures follow the line.
    assert each is not None
    assert each == pytest.approx(rate(TUMBLERS, "WESTMARK", date(2025, 3, 1), 1000.0, 200.0, "no.")[0])
    assert rate(TUMBLERS, "WESTMARK", date(2025, 3, 1), 1000.0, 200.0, "KG") == (None, 1)


def test_a_month_before_the_store_has_no_statutory_rate(schedule: Store) -> None:
    cells = [cell(PLATES, "CHINA", "2024-12"), cell(PLATES, "CHINA", "2025-03")]
    rated = marts.statutory(cells, marts.engine(schedule), date(2025, 1, 1))
    assert np.isnan(rated.statutory[0])
    assert rated.statutory[1] == pytest.approx(0.475)
    assert rated.dropped == {"month before the first stored release": 1}


def fixed(rates: dict[str, float]) -> marts.Rate:
    def rate(
        line: str, origin: str, day: date, value: float, q: float, unit: str
    ) -> tuple[float | None, int]:
        del line, value, q, unit
        return rates.get(f"{origin} {day:%Y-%m}"), 0

    return rate


def test_the_gap_input_keeps_the_effective_rate_under_either_weight() -> None:
    cells = [
        cell(PLATES, "A", "2025-01", dutiable=100.0, consumption=200.0, duty=20.0),
        cell(PLATES, "B", "2025-01", dutiable=300.0, consumption=300.0, duty=30.0),
        cell(PLATES, "C", "2025-01", dutiable=0.0, duty=0.0),
    ]
    rated = marts.statutory(
        cells, fixed({"A 2025-01": 0.25, "B 2025-01": 0.10, "C 2025-01": 0.0}), date(2025, 1, 1)
    )
    on_dutiable = marts.gap_input(cells, rated)
    # (100 x (0.20 - 0.25) + 300 x (0.10 - 0.10)) / 400
    assert est.rate_gap(
        on_dutiable.unit, on_dutiable.value, on_dutiable.duty, on_dutiable.statutory
    ) == pytest.approx(-0.0125)
    assert on_dutiable.dropped == {"no dutiable or dutiable value": 1}
    on_consumption = marts.gap_input(cells, rated, weight="consumption")
    # (200 x (0.20 - 0.25) + 300 x 0) / 500
    assert est.rate_gap(
        on_consumption.unit, on_consumption.value, on_consumption.duty, on_consumption.statutory
    ) == pytest.approx(-0.02)
    with pytest.raises(ValueError):
        marts.gap_input(cells, rated, weight="general")


def test_the_panel_takes_the_first_move_of_five_points_and_drops_the_rest() -> None:
    months = [f"2025-{m:02d}" for m in range(1, 13)]
    rates = {f"MOVED {m}": (0.10 if i < 7 else 0.15) for i, m in enumerate(months)}
    rates |= {f"STEADY {m}": 0.10 for m in months}
    rates |= {f"SMALL {m}": (0.10 if i < 5 else 0.13) for i, m in enumerate(months)}
    rates |= {f"GAP {m}": 0.10 for m in months}
    cells = [
        cell(PLATES, origin, m, quantity=float(i + 1))
        for origin in ("MOVED", "STEADY", "SMALL", "GAP")
        for i, m in enumerate(months)
        if not (origin == "GAP" and m == "2025-04")
    ]
    rated = marts.statutory(cells, fixed(rates), date(2025, 1, 1))
    panel = marts.panel_input(cells, rated)
    assert panel.units == ((PLATES, "MOVED"), (PLATES, "STEADY"))
    assert panel.event[0] == 7.0 and np.isnan(panel.event[1])
    assert panel.y.shape == (2, 12)
    assert panel.y[0, 2] == pytest.approx(np.log(3.0))
    assert panel.dropped == {
        "unit whose rate moved between one and five points": 1,
        "unit not in every month with a quantity and a rate": 1,
    }


def test_the_shares_compare_2023_with_the_latest_twelve_months() -> None:
    months = [f"{y}-{m:02d}" for y in (2023, 2024, 2025) for m in range(1, 13)]
    cells = [cell(PLATES, "A", m, general=10.0) for m in months]
    cells += [cell(PLATES, "B", m, general=30.0) for m in months if m >= "2025-01"]
    cells += [cell(TUMBLERS, "A", m, general=5.0) for m in months if m < "2024-01"]
    (family,) = marts.share_input(cells)
    assert family.lines == (PLATES,)
    assert family.origins == ("A", "B")
    assert family.before.tolist() == [[120.0, 0.0]]
    assert family.after.tolist() == [[120.0, 360.0]]
    change, within, between = est.shift_share(family.before, family.after, 0)
    assert change == pytest.approx(-0.75)
    assert within + between == pytest.approx(change)


def test_the_stored_mart_reads_back_the_same_cells_and_rates(tmp_path: Path) -> None:
    cells = [cell(PLATES, "A", "2025-01"), cell(PLATES, "B", "2025-02", duty=0.0)]
    rated = marts.statutory(cells, fixed({"A 2025-01": 0.25}), date(2025, 1, 1))
    marts.save(cells, rated, tmp_path / "cells.parquet")
    back, back_rated = marts.load(tmp_path / "cells.parquet")
    assert back == cells
    assert back_rated.statutory[0] == 0.25 and np.isnan(back_rated.statutory[1])
