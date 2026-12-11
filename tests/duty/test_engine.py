"""The duty engine on a synthetic schedule: worked examples, the rules it reads from line text, and
properties that hold for any value."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from tenthdigit_duty import DutyRequest, NotInSchedule, assess
from tenthdigit_duty.engine import Duty
from tenthdigit_schedule.store import Store

from tests.duty.schedule import CHANGE, built

WORKED = json.loads((Path(__file__).parents[1] / "fixtures" / "duty" / "worked.json").read_text())["examples"]


@pytest.fixture(scope="module")
def schedule(tmp_path_factory: pytest.TempPathFactory) -> Store:
    return built(tmp_path_factory.mktemp("duty"))


def run(s: Store, **kw: object) -> Duty:
    return assess(s, DutyRequest.model_validate(kw))


@pytest.mark.parametrize("example", WORKED, ids=[e["name"] for e in WORKED])
def test_each_worked_example_matches_its_written_arithmetic(
    schedule: Store, example: dict[str, object]
) -> None:
    duty = assess(schedule, DutyRequest.model_validate(example["request"]))
    assert duty.base.amount == Decimal(str(example["base"]))
    by_status = {
        s: {m.line.display: m.amount for m in duty.measures if m.status == s}
        for s in ("applied", "depends", "not applied")
    }
    assert {k: str(v) for k, v in by_status["applied"].items()} == example["applied"]
    assert sorted(by_status["depends"]) == sorted(example.get("depends", []))  # type: ignore[call-overload]
    assert sorted(by_status["not applied"]) == sorted(example.get("not_applied", []))  # type: ignore[call-overload]
    assert duty.total == Decimal(str(example["total"]))


def test_every_figure_cites_a_line_version(schedule: Store) -> None:
    duty = run(schedule, code="6911.10.10.00", origin="China", entry_date="2025-03-01", value="1000.00")
    assert duty.base.line is not None and duty.base.line.display == "6911.10.10"
    assert duty.base.line.release == "2025HTSBasic"
    for m in duty.measures:
        assert m.line.release and m.line.valid_from <= date(2025, 3, 1)


def test_a_rate_change_reads_as_of_the_entry_date(schedule: Store) -> None:
    before = run(schedule, code="6911.10.10.00", origin="Westmark", entry_date="2025-05-31", value="100.00")
    after = run(
        schedule, code="6911.10.10.00", origin="Westmark", entry_date=CHANGE.isoformat(), value="100.00"
    )
    assert before.base.rate_text == "25%" and after.base.rate_text == "20%"
    assert before.base.line and after.base.line and before.base.line.release != after.base.line.release
    westmark = [m for m in after.applied() if m.line.display == "9903.99.02"]
    assert westmark and westmark[0].ad_valorem == Decimal("0.3")


def test_a_terminated_line_and_a_finding_are_never_applied(schedule: Store) -> None:
    duty = run(schedule, code="6911.10.10.00", origin="Westmark", entry_date="2025-03-01", value="100.00")
    codes = {m.line.display: m for m in duty.measures}
    assert codes["9903.99.05"].status == "not applied" and "terminated" in codes["9903.99.05"].reason
    assert "9903.99.06" not in codes


def test_a_line_that_names_goods_by_a_note_is_never_in_the_total(schedule: Store) -> None:
    duty = run(schedule, code="7323.93.00.80", origin="China", entry_date="2025-03-01", value="100.00")
    eighty_eight = {m.line.display: m for m in duty.measures}["9903.88.15"]
    assert eighty_eight.status == "depends" and "20(r)" in eighty_eight.reason
    assert duty.total == Decimal("15.00")  # Free, plus 9903.99.04 at 15%; 9903.88.15 stays out


def test_a_specific_rate_without_its_quantity_gives_no_figure(schedule: Store) -> None:
    duty = run(schedule, code="7013.37.10.00", origin="Eastmark", entry_date="2025-03-01", value="600.00")
    assert duty.base.amount is None and "no." in duty.base.reason and duty.total is None


def test_a_rate_the_parser_cannot_read_gives_no_figure(schedule: Store) -> None:
    duty = run(schedule, code="9405.11.00.00", origin="Eastmark", entry_date="2025-03-01", value="600.00")
    assert duty.base.amount is None and duty.base.kind == "not_parsed" and duty.total is None


def test_a_code_not_in_force_is_refused(schedule: Store) -> None:
    with pytest.raises(NotInSchedule):
        run(schedule, code="6911.10.10.00", origin="China", entry_date="2024-06-01", value="1.00")


def test_every_result_says_what_it_leaves_out(schedule: Store) -> None:
    duty = run(schedule, code="6911.10.10.00", origin="China", entry_date="2025-03-01", value="1.00")
    assert any("special" in n for n in duty.not_modeled) and "not modeled" in duty.reading


@settings(max_examples=60, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    value=st.decimals(min_value=Decimal("0.01"), max_value=Decimal("9999999.99"), places=2),
    origin=st.sampled_from(["China", "Westmark", "Eastmark", "Southmark", "Northmark", "Nowhere"]),
    code=st.sampled_from(["6911.10.10.00", "7323.93.00.80"]),
    day=st.dates(min_value=date(2025, 1, 1), max_value=date(2026, 12, 31)),
)
def test_a_duty_is_never_negative_and_dropping_a_measure_never_raises_it(
    schedule: Store, value: Decimal, origin: str, code: str, day: date
) -> None:
    duty = run(schedule, code=code, origin=origin, entry_date=day.isoformat(), value=str(value))
    assert duty.total is not None and duty.total >= 0
    applied = duty.applied()
    assert duty.total == duty.base.amount + sum((m.amount for m in applied), Decimal("0.00"))
    for m in applied:
        assert m.amount >= 0 and duty.total - m.amount <= duty.total
    double = run(schedule, code=code, origin=origin, entry_date=day.isoformat(), value=str(value * 2))
    assert double.total is not None and double.total >= duty.total
