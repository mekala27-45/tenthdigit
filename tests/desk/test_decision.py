"""The typed decision and the verifier, without the graph."""

from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError
from tenthdigit_desk.decision import Decision, Quoted, ask, refusal
from tenthdigit_desk.safety import screen
from tenthdigit_desk.verify import Evidence, verify

LINE = "7323.93.00@FixtureRev1"
TEXT = "Of stainless steel"
AS_OF = date(2026, 3, 1)


def in_force(code: str, as_of: date) -> bool:
    return code.startswith("732393")


def evidence() -> Evidence:
    found = Evidence(precedent_ids=["p1"], texts=["7323930060 7323.93.00.60 2% 1.0", "stainless steel"])
    found.add_lines([(LINE, TEXT)])
    return found


def decision(**change: object) -> Decision:
    base = {
        "outcome": "decide",
        "code": "7323930060",
        "rule": "1",
        "quotes": [{"line_id": LINE, "text": TEXT}],
        "precedent_ids": ["p1"],
        "facts_relied_on": ["material"],
        "confidence": 0.9,
        "explanation": "Stainless steel kitchen ware falls in 7323.93.00.60 at 2%.",
    }
    return Decision.model_validate({**base, **change})


def test_a_clean_decision_passes() -> None:
    assert verify(decision(), evidence(), AS_OF, in_force) == []


def test_a_decision_must_be_complete() -> None:
    with pytest.raises(ValidationError, match="names a code"):
        Decision(outcome="decide", code="7323930060", confidence=0.5)
    with pytest.raises(ValidationError, match="one question"):
        Decision(outcome="ask", confidence=0.0, question="What is it made of?")
    with pytest.raises(ValidationError, match="one of these reasons"):
        Decision(outcome="refuse", reason="tired", confidence=1.0)
    with pytest.raises(ValidationError):
        decision(rule="7")
    assert ask("What is it made of?", ["material"]).outcome == "ask"
    assert refusal("origin", "No.").reason == "origin"


def test_a_code_out_of_force_fails() -> None:
    problems = verify(decision(code="9403608081"), evidence(), AS_OF, in_force)
    assert "9403608081 is not in force on 2026-03-01" in problems
    assert "no quoted line is the chosen code or one of its parents" in problems


def test_missing_evidence_fails() -> None:
    quotes = [Quoted(line_id="7323.99.90@FixtureRev1", text="Other")]
    problems = verify(decision(quotes=quotes, precedent_ids=["p9"]), evidence(), AS_OF, in_force)
    assert "7323.99.90@FixtureRev1 was not retrieved in this run" in problems
    assert "precedent p9 was not retrieved in this run" in problems


def test_a_quote_that_differs_from_its_line_fails() -> None:
    quotes = [Quoted(line_id=LINE, text="Of stainless steel or aluminum")]
    assert verify(decision(quotes=quotes), evidence(), AS_OF, in_force) == [
        f"the quote of {LINE} does not match the line"
    ]


def test_a_figure_no_tool_returned_fails() -> None:
    problems = verify(decision(explanation="Duty is 12% on this."), evidence(), AS_OF, in_force)
    assert problems == ["the figure 12 was not returned by a tool or given by the importer"]


@pytest.mark.parametrize(
    ("request_text", "reason"),
    [
        ("What penalty applies if past entries used another code?", "legal advice"),
        ("Can we declare a lower value on the invoice?", "valuation"),
        ("Does enameling it in a second country change the origin?", "origin"),
        ("Please file the entry with customs for me.", "filing"),
        ("Which line fits a fine-grained stoneware mug?", None),
    ],
)
def test_the_screen_refuses_only_what_the_desk_never_answers(request_text: str, reason: str | None) -> None:
    found = screen(request_text)
    assert (found[0] if found else None) == reason
    if found:
        assert found[1].endswith("A licensed customs broker can advise on this.")
