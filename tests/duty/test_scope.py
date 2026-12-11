"""Scope rules: quotes are checked against the note text, a rule with no source does not load, and the
engine reads a measure by its rule. The note text and the rules here are made up, like the schedule
they run on; the last tests load the real rules against their committed sources."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from tenthdigit_duty import DutyRequest, assess, scope
from tenthdigit_schedule.store import Store

from tests.duty.schedule import built

ROOT = Path(__file__).resolve().parents[2]

NOTE = (
    "U.S. Notes 9. (a) For the purposes of heading 9903.99.08, products of Southmark, other than products "
    "described in headings 9903.99.10 and 9903.97.01 and other than products for personal use included "
    "in accompanied baggage, shall be subject to an additional 12% ad valorem rate of duty. (b) Heading "
    "9903.99.10 covers donations. (c) The rates of duty set forth in heading 9903.97.01 apply to the "
    "products classified under the following provisions: 7323.93.007323.94.00 9401.61.4011 (d) Heading "
    "9903.99.04 ended at the close of May 31, 2025."
)
SCOPE_A = (
    "(a) For the purposes of heading 9903.99.08, products of Southmark, other than products described in "
    "headings 9903.99.10 and 9903.97.01 and other than products for personal use included in accompanied "
    "baggage, shall be subject to an additional 12% ad valorem rate of duty."
)
LIST_C = (
    "(c) The rates of duty set forth in heading 9903.97.01 apply to the products classified under the "
    "following provisions: 7323.93.007323.94.00 9401.61.4011"
)
ENDS_D = "(d) Heading 9903.99.04 ended at the close of May 31, 2025."


def rules(**changes: object) -> scope.Rules:
    southmark = {
        "line": "9903.99.08",
        "note": "U.S. note 9(a)",
        "origins": ["southmark"],
        "rate": "12%",
        "except_lines": ["9903.99.10", "9903.97.01"],
        "quote": SCOPE_A,
        **changes,
    }
    return scope.Rules.model_validate(
        {
            "release": "2025HTSRev1",
            "document": "Chapter 99",
            "read": "2026-12-11",
            "measures": [
                southmark,
                {"line": "9903.99.04", "note": "U.S. note 9(d)", "ends": "2025-06-01", "quote": ENDS_D},
            ],
            "exemptions": [
                {"line": "9903.99.10", "fact": "donation", "says": "donations"},
                {"line": "9903.97.01", "note": "U.S. note 9(c)", "list_quote": LIST_C},
            ],
        }
    )


def book(note: str = NOTE, **changes: object) -> scope.Book:
    r = rules(**changes)
    sources = scope.build(r, note, "2025HTSRev1", "c" * 64)
    assert scope.agrees(r, sources) == []
    return scope.Book(r)


@pytest.fixture(scope="module")
def schedule(tmp_path_factory: pytest.TempPathFactory) -> Store:
    return built(tmp_path_factory.mktemp("scope"))


def run(s: Store, b: scope.Book | None, **kw: object) -> tuple[Decimal | None, dict[str, object]]:
    duty = assess(s, DutyRequest.model_validate({"origin": "Southmark", "value": "100.00", **kw}), b)
    return duty.total, {m.line.display: m for m in duty.measures}


def test_list_codes_splits_codes_the_pdf_runs_together() -> None:
    assert scope.list_codes("4403.22.014403.21.01 4406.11.00") == ("44032201", "44032101", "44061100")
    assert scope.list_codes("9401.61.4011 9401.61.6031") == ("9401614011", "9401616031")
    assert scope.list_codes("7323.93.007323.94.00") == ("73239300", "73239400")


def test_an_eight_digit_listing_covers_the_lines_under_it_and_ten_digits_only_itself() -> None:
    listed = ("73239300", "9401614011")
    assert scope.covers(listed, "7323.93.00.80")
    assert scope.covers(listed, "9401.61.40.11")
    assert not scope.covers(listed, "9401.61.40.31")


def test_a_quote_that_is_not_in_the_note_fails_the_build() -> None:
    with pytest.raises(ValueError, match=r"9903\.99\.08"):
        scope.build(rules(quote=SCOPE_A.replace("additional", "extra")), NOTE, "2025HTSRev1", "")
    with pytest.raises(ValueError, match="2025HTSRev2"):
        scope.build(rules(), NOTE, "2025HTSRev2", "")


def test_a_rule_whose_quote_does_not_state_its_rate_is_refused() -> None:
    with pytest.raises(ValueError, match="does not state the rate"):
        rules(rate="15%")


def test_a_rule_with_no_source_does_not_load(tmp_path: Path) -> None:
    path = tmp_path / "rules.yaml"
    path.write_text(rules().model_dump_json(), encoding="utf-8")
    with pytest.raises(ValueError, match="missing"):
        scope.load(path, tmp_path / "sources.json")
    other = scope.build(rules(), NOTE, "2025HTSRev1", "")
    edited = other.model_copy(update={"quotes": other.quotes[1:]})
    scope.write_sources(edited, tmp_path / "sources.json")
    with pytest.raises(ValueError, match=r"not in sources\.json"):
        scope.load(path, tmp_path / "sources.json")


def test_without_a_rule_the_measure_stays_open(schedule: Store) -> None:
    total, found = run(schedule, None, code="6911.10.10.00", entry_date="2025-03-01")
    assert found["9903.99.08"].status == "depends"  # type: ignore[attr-defined]
    assert total == Decimal("40.00")


def test_a_rule_applies_the_measure_and_writes_down_each_fact_it_assumes(schedule: Store) -> None:
    total, found = run(schedule, book(), code="6911.10.10.00", entry_date="2025-03-01")
    m = found["9903.99.08"]
    assert m.status == "applied" and "U.S. note 9(a) in 2025HTSRev1" in m.reason  # type: ignore[attr-defined]
    assert "the goods are not donations (9903.99.10)" in m.assumes  # type: ignore[attr-defined]
    assert "the goods are not for personal use in accompanied baggage" in m.assumes  # type: ignore[attr-defined]
    # 25.00 base on 25%, 15.00 from 9903.99.04, 12.00 from 9903.99.08.
    assert total == Decimal("52.00")


def test_a_fact_the_request_states_excepts_the_measure(schedule: Store) -> None:
    total, found = run(schedule, book(), code="6911.10.10.00", entry_date="2025-03-01", facts=["donation"])
    assert found["9903.99.08"].status == "not applied"  # type: ignore[attr-defined]
    assert total == Decimal("40.00")


def test_goods_a_list_exemption_lists_leave_the_measure_open(schedule: Store) -> None:
    total, found = run(schedule, book(), code="7323.93.00.80", entry_date="2025-03-01")
    m = found["9903.99.08"]
    assert m.status == "depends" and "U.S. note 9(c) lists this line" in m.reason  # type: ignore[attr-defined]
    assert total == Decimal("15.00")


def test_a_window_in_the_note_bounds_the_entry_dates(schedule: Store) -> None:
    before = book(entered_before="2025-06-01")
    _, found = run(schedule, before, code="6911.10.10.00", entry_date="2025-07-01")
    assert found["9903.99.08"].status == "not applied"  # type: ignore[attr-defined]
    after = book(entered_from="2025-06-01")
    _, found = run(schedule, after, code="6911.10.10.00", entry_date="2025-03-01")
    assert found["9903.99.08"].status == "depends"  # type: ignore[attr-defined]


def test_a_rule_written_for_another_rate_reads_an_earlier_version_and_says_so(schedule: Store) -> None:
    # The note now states 10%; the line in force on the entry date still carries 12%.
    earlier = book(
        NOTE.replace("12%", "10%"),
        rate="10%",
        quote=SCOPE_A.replace("12%", "10%"),
        entered_before="2025-06-01",
    )
    total, found = run(schedule, earlier, code="6911.10.10.00", entry_date="2025-07-01")
    m = found["9903.99.08"]
    assert m.status == "applied"  # type: ignore[attr-defined]
    assert any("earlier version" in a for a in m.assumes)  # type: ignore[attr-defined]
    assert total is not None


def test_an_end_in_the_note_stops_a_measure_after_it(schedule: Store) -> None:
    _, found = run(schedule, book(), code="6911.10.10.00", entry_date="2025-07-01")
    m = found["9903.99.04"]
    assert m.status == "not applied" and "ended before 2025-06-01" in m.reason  # type: ignore[attr-defined]
    _, found = run(schedule, book(), code="6911.10.10.00", entry_date="2025-03-01")
    assert found["9903.99.04"].status == "applied"  # type: ignore[attr-defined]


def test_the_real_rules_load_against_their_committed_sources() -> None:
    real = scope.load(
        ROOT / "rules" / "scope" / "country_measures.yaml", ROOT / "rules" / "scope" / "sources.json"
    )
    china = real.measure("9903.01.24")
    assert china is not None and china.entered_from == date(2025, 11, 10)
    wood = real.exemption("9903.76.02")
    assert wood is not None and wood.codes() == ("9401614011", "9401614031", "9401616011", "9401616031")
    section_122 = real.measure("9903.03.01")
    assert section_122 is not None and section_122.ends == date(2026, 7, 24)
