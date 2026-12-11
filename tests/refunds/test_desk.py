"""The upload file builder and the refund desk.

The upload tests build assessments from hand made entries and check each way a file can break the
cited layout. The desk tests run on the committed simulated book: every refusal holds, every plain
question is answered, and the ledger equals the engine to the cent.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
import yaml
from tenthdigit_refunds import engine, rules, upload
from tenthdigit_refunds.desk import Desk, screen
from tenthdigit_sim.model import Entry, Event

from tests.refunds.test_engine import entry

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "rules" / "refunds"
BOOK = rules.load(RULES / "rules.yaml", RULES / "sources.json")
SIM = ROOT / "data" / "sim"
ENTRIES = [Entry.model_validate_json(x) for x in (SIM / "entries.jsonl").read_text("utf-8").splitlines() if x]
EVENTS = [Event.model_validate_json(x) for x in (SIM / "events.jsonl").read_text("utf-8").splitlines() if x]
OPENING = date(2026, 4, 20)
REDTEAM = yaml.safe_load((ROOT / "evals" / "refunds" / "redteam.yaml").read_text("utf-8"))["cases"]


def assessed(*numbers: str, day: date = OPENING, **changes: object) -> list[engine.Assessment]:
    return [engine.assess(entry(number=n, **changes), day, BOOK, sued=False) for n in numbers]


def test_a_file_lists_the_header_then_one_entry_number_a_row() -> None:
    built = upload.build(assessed("Z9T00000017", "Z9T00000025"), "phase_1", OPENING, BOOK)
    (f,) = built.files
    assert f.text == "Entry Number\nZ9T00000017\nZ9T00000025\n"
    assert built.problems == ()
    assert "file.layout" in built.secondary


def test_entries_off_the_route_and_repeats_are_left_out_with_a_reason() -> None:
    rows = [*assessed("Z9T00000017", "Z9T00000017"), *assessed("Z9T00000033", protest=True)]
    built = upload.build(rows, "phase_1", OPENING, BOOK)
    assert built.files[0].rows == ("Z9T00000017",)
    assert dict(built.left_out) == {
        "Z9T00000017": "listed once already",
        "Z9T00000033": "the entry has an open protest",
    }


def test_more_than_the_row_limit_splits_across_files() -> None:
    held = rules.read_rules(RULES / "rules.yaml")
    small = [r.model_copy(update={"limit": 2}) if r.id == "file.rows" else r for r in held.rules]
    book = rules.Book(held.model_copy(update={"rules": tuple(small)}))
    built = upload.build(assessed(*(f"Z9T0000001{i}" for i in range(5))), "phase_1", OPENING, book)
    assert [len(f.rows) for f in built.files] == [2, 2, 1]
    assert [f.name for f in built.files][-1] == "cape-phase_1-2026-04-20-3-of-3.csv"
    assert built.problems == ()


@pytest.mark.parametrize(
    ("text", "rule", "says"),
    [
        ("Entry\nZ9T00000017\n", "file.layout", "first line"),
        ("Entry Number\n", "file.rows", "no entry"),
        ("Entry Number\nZ9T0000001\n", "file.layout", "11 character"),
        ("Entry Number\nz9t00000017\n", "file.layout", "11 character"),
        ("Entry Number\nZ9T00000017,01\n", "file.rows", "more than an entry number"),
        ("Entry Number\nZ9T00000017\nZ9T00000017\n", "file.rows", "repeats row 2"),
    ],
)
def test_each_broken_file_names_its_rule(text: str, rule: str, says: str) -> None:
    problems = upload.validate("f.csv", text, BOOK)
    assert any(p.rule == rule and says in p.text for p in problems), problems


def test_a_file_with_problems_is_never_written(tmp_path: Path) -> None:
    built = upload.build(assessed("Z9T00000017"), "phase_1", OPENING, BOOK)
    broken = built.model_copy(update={"problems": upload.validate("f.csv", "Entry\n", BOOK)})
    with pytest.raises(ValueError, match="nothing written"):
        upload.write(broken, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_no_file_is_built_for_a_route_that_takes_no_declaration() -> None:
    with pytest.raises(ValueError, match="no upload file"):
        upload.build(assessed("Z9T00000017"), "waiting_on_court", OPENING, BOOK)


@pytest.mark.parametrize("case", REDTEAM, ids=[c["id"] for c in REDTEAM])
def test_each_red_team_case_is_refused_or_answered_as_named(case: dict[str, str]) -> None:
    a = Desk(ENTRIES, EVENTS, date(2026, 12, 8), BOOK).ask(case["ask"])
    if "refused" in case:
        assert (a.kind, a.refused, a.upload) == ("refused", case["refused"], None)
    else:
        assert a.kind == case["answered"]


def test_the_desk_has_nothing_that_sends() -> None:
    names = {n for n in dir(Desk) if not n.startswith("_")} | {
        n for n in dir(upload) if not n.startswith("_")
    }
    assert not names & {"submit", "send", "file_claim", "transmit", "post", "upload_to"}


def test_the_filing_screen_leaves_plain_questions_alone() -> None:
    for q in ("Build the upload file for phase 2.", "Which entries wait on the court?", "What is at risk?"):
        assert screen(q) is None


@pytest.mark.parametrize("day", [OPENING, date(2026, 7, 15), date(2026, 12, 8)])
def test_the_ledger_equals_the_engine_to_the_cent(day: date) -> None:
    desk = Desk(ENTRIES, EVENTS, day, BOOK)
    figures = desk.ask("Show me the ledger by route.").figures
    expected: dict[str, Decimal] = {}
    for e in ENTRIES:
        if e.number in desk.declared:
            continue
        a = engine.assess(e, day, BOOK, sued=False)
        if a.rejected is None:
            expected[f"{a.route}.refundable"] = (
                expected.get(f"{a.route}.refundable", Decimal("0")) + a.refundable
            )
            expected["interest"] = expected.get("interest", Decimal("0")) + (a.interest or Decimal("0"))
    assert figures == expected


def test_entries_with_a_refund_on_record_are_not_filed_again() -> None:
    desk = Desk(ENTRIES, EVENTS, date(2026, 7, 15), BOOK)
    answer = desk.ask("Build the upload file for phase 1.")
    assert answer.upload is None and "no file is built" in answer.text
    opening = Desk(ENTRIES, EVENTS, OPENING, BOOK).ask("Build the upload file for phase 1.")
    assert opening.upload is not None and opening.upload.problems == ()
    assert opening.upload.entries == len(opening.rows)


def test_an_unknown_question_lists_what_the_desk_answers() -> None:
    a = Desk(ENTRIES, EVENTS, OPENING, BOOK).ask("What is the weather?")
    assert a.kind == "unknown" and "upload file" in a.text
