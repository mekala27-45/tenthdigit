"""The simulated world and the committed simulated data.

The world tests build entries by hand. The data tests read data/sim/ as committed: every record is
labeled simulated, the planted cases cover every outcome ten times and agree with the world, and the
summary counts what the files hold. CI rebuilds the files from the seed on the real store and fails
when they differ.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from tenthdigit_sim import Entry, Event, Planted, Product, world
from tenthdigit_sim.model import PAYMENTS, REJECTIONS, ROUTES, EntryLine, MeasureDuty
from tenthdigit_sim.planted import check

ROOT = Path(__file__).resolve().parents[2]
SIM = ROOT / "data" / "sim"


def line(ieepa: str = "100.00", section_301: str = "0") -> EntryLine:
    measures = [
        MeasureDuty(
            line="9903.01.24",
            release="2025HTSRev30",
            rate="+ 10%",
            status="applied",
            amount=Decimal(ieepa),
            deposited=Decimal(ieepa),
        ),
        MeasureDuty(
            line="9903.88.15",
            release="2025HTSRev30",
            rate="+ 7.5%",
            status="applied",
            amount=Decimal(section_301),
            deposited=Decimal(section_301),
        ),
    ]
    return EntryLine(
        product="P001",
        code="6911.10.10.00",
        origin="China",
        units=100,
        value=Decimal("1000.00"),
        base_line="6911.10.10",
        base_release="2025HTSRev30",
        base_rate="25%",
        base=Decimal("250.00"),
        measures=tuple(measures),
    )


def entry(**changes: object) -> Entry:
    fields: dict[str, object] = {
        "number": "Z9T00000017",
        "type": "01",
        "entry_date": date(2025, 9, 2),
        "origin": "China",
        "lines": (line(),),
        "liquidation_date": date(2026, 7, 20),
        **changes,
    }
    return Entry.model_validate(fields)


def test_only_ieepa_lines_count_toward_the_refund() -> None:
    e = entry(lines=(line("100.00", "75.00"),))
    assert world.ieepa_paid(e) == Decimal("100.00")
    assert e.deposited() == Decimal("425.00")


@pytest.mark.parametrize(
    ("changes", "why"),
    [
        ({"type": "47"}, "rejected_entry_type"),
        ({"lines": (line("0"),)}, "rejected_no_ieepa_line"),
        ({"protest": True}, "rejected_open_protest"),
        ({"drawback": True}, "rejected_drawback"),
        ({"reconciliation": True, "reconciliation_filed": True}, "rejected_reconciliation_filed"),
    ],
)
def test_the_portal_rejects_each_listed_kind_of_entry(changes: dict[str, object], why: str) -> None:
    e = entry(**changes)
    assert world.blocked(e) == why
    assert world.route(e, date(2026, 5, 1), sued=False) is None


def test_the_route_follows_liquidation_reconciliation_and_suit() -> None:
    unliquidated = entry()
    assert world.route(unliquidated, date(2026, 4, 19), sued=False) == "waiting_on_court"
    assert world.route(unliquidated, date(2026, 4, 20), sued=False) == "phase_1"
    recent = entry(liquidation_date=date(2026, 3, 1))
    assert world.route(recent, date(2026, 5, 20), sued=False) == "phase_1"
    assert world.route(recent, date(2026, 5, 21), sued=False) == "waiting_on_court"
    flagged = entry(reconciliation=True)
    assert world.route(flagged, date(2026, 5, 1), sued=False) == "waiting_on_court"
    assert world.route(flagged, date(2026, 6, 29), sued=False) == "phase_2"
    late_flag = entry(liquidation_date=date(2026, 1, 1), reconciliation=True)
    assert world.route(late_flag, date(2026, 6, 29), sued=False) == "waiting_on_court"
    final = entry(liquidation_date=date(2026, 1, 1))
    assert world.route(final, date(2026, 10, 5), sued=True) == "waiting_on_court"
    assert world.route(final, date(2026, 10, 6), sued=True) == "phase_3"
    outside = entry(liquidation_date=date(2026, 1, 1), origin="India")
    assert world.route(outside, date(2026, 10, 6), sued=False) is None


def test_simulated_interest_is_simple_and_rounded_to_the_cent() -> None:
    assert world.interest(Decimal("1000.00"), date(2025, 1, 1), date(2026, 1, 1)) == Decimal("70.00")
    assert world.interest(Decimal("100.00"), date(2025, 1, 1), date(2025, 1, 2)) == Decimal("0.02")


def records(name: str) -> list[dict[str, object]]:
    return [json.loads(row) for row in (SIM / name).read_text(encoding="utf-8").splitlines()]


@pytest.fixture(scope="module")
def data() -> dict[str, object]:
    return {
        "catalog": [Product.model_validate(p) for p in json.loads((SIM / "catalog.json").read_text("utf-8"))],
        "entries": [Entry.model_validate(r) for r in records("entries.jsonl")],
        "events": [Event.model_validate(r) for r in records("events.jsonl")],
        "planted": [Planted.model_validate(r) for r in records("planted.jsonl")],
        "summary": json.loads((SIM / "summary.json").read_text("utf-8")),
    }


def test_the_committed_files_parse_and_the_summary_counts_them(data: dict[str, object]) -> None:
    summary = data["summary"]
    assert isinstance(summary, dict)
    assert summary["simulated"] is True and summary["importer"] == "Larkfield Home Supply"
    assert summary["products"] == len(data["catalog"]) == 300  # type: ignore[arg-type]
    assert summary["entries"] == len(data["entries"])  # type: ignore[arg-type]
    assert summary["planted"] == len(data["planted"])  # type: ignore[arg-type]


def test_entry_numbers_are_eleven_characters_and_unique(data: dict[str, object]) -> None:
    entries: list[Entry] = data["entries"]  # type: ignore[assignment]
    planted: list[Planted] = data["planted"]  # type: ignore[assignment]
    numbers = [e.number for e in entries] + [p.entry.number for p in planted]
    assert all(len(n) == 11 for n in numbers)
    assert len(set(numbers)) == len(numbers)


def test_no_ieepa_duty_is_deposited_after_collection_ended(data: dict[str, object]) -> None:
    entries: list[Entry] = data["entries"]  # type: ignore[assignment]
    late = [e for e in entries if e.entry_date >= world.COLLECTION_ENDS]
    assert late and all(world.ieepa_paid(e) == 0 for e in late)
    assert any(world.ieepa_paid(e) > 0 for e in entries if e.entry_date < world.COLLECTION_ENDS)


def test_every_event_belongs_to_an_entry_and_refunds_follow_a_declaration(data: dict[str, object]) -> None:
    entries: dict[str, Entry] = {e.number: e for e in data["entries"]}  # type: ignore[attr-defined]
    for ev in data["events"]:  # type: ignore[attr-defined]
        e = entries[ev.entry]
        if ev.kind == "liquidation":
            assert ev.on == e.liquidation_date
        else:
            assert ev.on >= world.PHASE_1_OPENS + timedelta(days=45)
            assert ev.principal <= world.ieepa_paid(e)


def test_ten_planted_cases_for_every_outcome_and_each_agrees_with_the_world(data: dict[str, object]) -> None:
    planted: list[Planted] = data["planted"]  # type: ignore[assignment]
    counts = Counter(p.outcome for p in planted)
    assert set(counts) == {*ROUTES, *REJECTIONS, *PAYMENTS}
    assert all(n == 10 for n in counts.values())
    for p in planted:
        check(p)
        expected = Decimal("0") if p.outcome in REJECTIONS else world.ieepa_paid(p.entry)
        assert p.expected_principal == expected


def test_a_case_built_for_one_outcome_but_having_another_is_refused(data: dict[str, object]) -> None:
    planted: list[Planted] = data["planted"]  # type: ignore[assignment]
    first = next(p for p in planted if p.outcome == "phase_1")
    wrong = first.model_copy(update={"entry": first.entry.model_copy(update={"protest": True})})
    with pytest.raises(ValueError, match="built for phase_1, the world says None"):
        check(wrong)
