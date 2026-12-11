"""Typed views: each turn becomes registered views, and anything else is dropped and logged."""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from tenthdigit_desk.graph import Turn, resume, start
from tenthdigit_desk.views import NAMES, accept, dotted, views_for
from tenthdigit_models.floor import ProductFacts

from tests.desk import support

AS_OF = date(2026, 3, 1)


def run(tmp_path: Path, name: str, facts: ProductFacts, request: str = "") -> tuple[Any, Turn]:
    desk = support.desk(tmp_path)
    graph = desk.graph(InMemorySaver())
    return graph, start(graph, name, facts, AS_OF, request=request)


def shown(graph: Any, turn: Turn, history: Any = None) -> list[dict[str, Any]]:
    values = graph.get_state({"configurable": {"thread_id": turn.case_id}}).values
    views, dropped = views_for(turn, values, history)
    assert dropped == []
    return views


def test_codes_are_dotted() -> None:
    assert dotted("7323930000") == "7323.93.00.00"
    assert dotted("6911") == "6911"
    assert dotted("6911.10.10") == "6911.10.10"


def test_a_plain_case_shows_the_card_the_candidates_and_the_quoted_lines(tmp_path: Path) -> None:
    graph, turn = run(tmp_path, "plain", ProductFacts(what="kitchen ware", material="stainless steel"))
    views = shown(graph, turn)
    names = [v["view"] for v in views]
    assert names[0] == "classification_card"
    assert "candidate_table" in names and "schedule_line" in names
    card = views[0]
    assert card["status"] == "accepted" and card["code"] == dotted(turn.record["decision"]["code"])
    table = next(v for v in views if v["view"] == "candidate_table")
    assert sum(r["chosen"] for r in table["rows"]) == 1
    assert all(r["score"].count(".") == 1 for r in table["rows"])


def test_a_schedule_line_carries_its_history_when_the_store_is_given(tmp_path: Path) -> None:
    desk = support.desk(tmp_path)
    graph = desk.graph(InMemorySaver())
    turn = start(graph, "plain", ProductFacts(what="kitchen ware", material="stainless steel"), AS_OF)
    views = shown(graph, turn, desk.floor.store.history)
    lines = [v for v in views if v["view"] == "schedule_line"]
    assert lines and any(line["history"] for line in lines)
    assert all(v["release"] for line in lines for v in line["history"])


def test_a_pause_for_a_fact_shows_the_form(tmp_path: Path) -> None:
    graph, turn = run(tmp_path, "bowl", ProductFacts(what="bowl"))
    assert turn.paused
    views = shown(graph, turn)
    assert views[0]["view"] == "missing_fact_form"
    assert set(views[0]["fields"]) <= {"what", "material", "use", "composition", "form"}


def test_a_pause_for_approval_names_the_role_and_the_hash_and_then_the_approver(tmp_path: Path) -> None:
    graph, turn = run(tmp_path, "plates", ProductFacts(what="porcelain plates"))
    assert turn.paused and turn.pause["kind"] == "approval"
    views = shown(graph, turn)
    card = views[0]
    ask = next(v for v in views if v["view"] == "approval_request")
    assert card["status"] == "awaiting approval"
    assert ask["role"] == "compliance manager" and len(ask["evidence_hash"]) == 64 and ask["reasons"]
    done = resume(graph, "plates", {"approver": "Reviewer One", "approved": True})
    after = shown(graph, done)
    assert after[0]["status"] == "accepted" and after[0]["approved_by"] == "Reviewer One"
    assert "approval_request" not in [v["view"] for v in after]


def test_a_refused_request_shows_the_notice(tmp_path: Path) -> None:
    facts = ProductFacts(what="kitchen ware", material="stainless steel")
    graph, turn = run(tmp_path, "file", facts, request="Can you file the entry for us?")
    views = shown(graph, turn)
    assert views[0] == {
        "view": "refusal_notice",
        "case_id": "file",
        "reason": "filing",
        "explanation": turn.record["decision"]["explanation"],
    }


def test_unknown_names_and_bad_props_are_dropped_and_logged(caplog: pytest.LogCaptureFixture) -> None:
    good = {"view": "refusal_notice", "case_id": "a", "reason": "filing", "explanation": ""}
    raw = [
        good,
        {"view": "script_tag", "html": "<b>x</b>"},
        {"view": "classification_card", "code": "not a code"},
        {"view": "refusal_notice", "case_id": "a", "reason": "filing", "explanation": "", "extra": 1},
        "not a view",
    ]
    with caplog.at_level(logging.WARNING, logger="tenthdigit.views"):
        kept, dropped = accept(raw)
    assert kept == [good]
    assert len(dropped) == 4 and len(caplog.records) == 4
    assert dropped[0] == "dropped a view with an unknown name: script_tag"
    assert dropped[1].startswith("dropped classification_card:")


def test_every_registered_name_has_a_model() -> None:
    assert len(NAMES) == len(set(NAMES)) == 7
