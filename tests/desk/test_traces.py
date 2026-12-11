"""Spans and cost for a desk run: one trace per case across a pause, no content captured, and the
tokens and shadow price of each decision."""

from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pytest
from tenthdigit_desk.graph import resume, start
from tenthdigit_desk.reasoners import FloorReasoner, ModelReasoner
from tenthdigit_models.floor import ProductFacts
from tenthdigit_providers.cassettes import Store
from tenthdigit_providers.ledger import Ledger
from tenthdigit_providers.models import ModelCaller
from tenthdigit_tracing import ATTR, CONTENT_ATTRIBUTES, ParquetSpanExporter, install

from tests.desk import support
from tests.desk.test_model_reasoner import STEEL, floor_answer, groq
from tests.fakes import Scripted

AS_OF = date(2026, 3, 1)
PRICED_DAY = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)


@pytest.fixture
def exporter() -> ParquetSpanExporter:
    e = install()
    e.clear()
    return e


def by_trace(exporter: ParquetSpanExporter) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for row in exporter.rows():
        out.setdefault(row["trace_id"], []).append(row)
    return out


def test_a_floor_run_has_an_agent_span_with_tool_reason_and_verify_children(
    tmp_path: Path, exporter: ParquetSpanExporter
) -> None:
    turn = start(support.desk(tmp_path).graph(None), "trace-1", STEEL, AS_OF)
    assert turn.record is not None and turn.record["status"] == "accepted"
    traces = by_trace(exporter)
    assert len(traces) == 1
    rows = next(iter(traces.values()))
    names = [r["name"] for r in rows]
    assert names.count("invoke_agent desk") == 1
    for name in ("execute_tool floor_classify", "execute_tool load_skill", "tenthdigit_reason floor"):
        assert name in names
    assert "tenthdigit_verify" in names
    agent = next(r for r in rows if r["name"] == "invoke_agent desk")
    assert agent["attributes"][ATTR["conversation"]] == "trace-1"
    assert agent["attributes"]["tenthdigit.status"] == "accepted"
    assert all(r["parent_id"] is not None for r in rows if r is not agent)


def test_a_resumed_case_joins_the_trace_it_started_in(tmp_path: Path, exporter: ParquetSpanExporter) -> None:
    graph = support.desk(tmp_path).graph(support.saver(tmp_path / "c.sqlite"))
    paused = start(graph, "trace-2", ProductFacts(what="bowl"), AS_OF)
    assert paused.paused
    done = resume(graph, "trace-2", {"material": "stainless steel", "use": "kitchen ware"})
    assert done.record is not None
    traces = by_trace(exporter)
    assert len(traces) == 1
    agents = [r for r in next(iter(traces.values())) if r["name"] == "invoke_agent desk"]
    assert len(agents) == 2
    assert agents[0]["attributes"]["tenthdigit.paused"] == "fact"
    assert agents[1]["parent_id"] == agents[0]["span_id"]


def test_no_span_carries_the_product_text_or_the_decision_text(
    tmp_path: Path, exporter: ParquetSpanExporter
) -> None:
    facts = ProductFacts(what="kitchen ware", material="stainless steel", origin="made by Riverbend Works")
    turn = start(support.desk(tmp_path).graph(None), "trace-3", facts, AS_OF)
    assert turn.record is not None
    explanation = turn.record["decision"]["explanation"]
    for row in exporter.rows():
        for key, value in row["attributes"].items():
            assert key not in CONTENT_ATTRIBUTES
            assert "Riverbend" not in str(value)
            assert explanation[:40] not in str(value)


def test_a_floor_decision_costs_no_tokens(tmp_path: Path) -> None:
    turn = start(support.desk(tmp_path).graph(None), "cost-1", STEEL, AS_OF)
    cost = turn.record["cost"] if turn.record else {}
    assert cost["model_calls"] == 0 and cost["input_tokens"] == 0 and cost["output_tokens"] == 0
    assert cost["shadow_usd"] == "0.00000000"
    assert cost["note"].startswith("no model was called")


def test_a_model_decision_reports_its_tokens_and_a_shadow_price(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, exporter: ParquetSpanExporter
) -> None:
    monkeypatch.setenv("TENTHDIGIT_CASSETTES", "record")
    fake = Scripted(answers=[floor_answer(tmp_path)])
    caller = ModelCaller(
        groq(), Ledger.memory(), Store(tmp_path / "cassettes"), "desk-v1", "t", factory=lambda p: fake
    )
    desk = support.desk(tmp_path, reasoners=[ModelReasoner(caller), FloorReasoner()])
    desk.clock = lambda: PRICED_DAY
    turn = start(desk.graph(None), "cost-2", STEEL, AS_OF)
    assert turn.record is not None and turn.record["reasoner"] == "groq"
    cost = turn.record["cost"]
    assert cost["model_calls"] == 1 and cost["replayed_calls"] == 0
    assert cost["input_tokens"] == 50 and cost["output_tokens"] == 30
    # 50 input tokens at 0.15 dollars and 30 output tokens at 0.60 dollars per million.
    assert cost["shadow_usd"] == "0.00002550"
    assert cost["priced_on"] == "2026-12-11"
    chat = [r for r in exporter.rows() if r["name"].startswith("chat ")]
    assert chat and chat[0]["attributes"][ATTR["provider"]] == "groq"


def test_a_model_with_no_price_that_day_has_no_shadow_price(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TENTHDIGIT_CASSETTES", "record")
    fake = Scripted(answers=[floor_answer(tmp_path)])
    caller = ModelCaller(
        groq(), Ledger.memory(), Store(tmp_path / "cassettes"), "desk-v1", "t", factory=lambda p: fake
    )
    desk = support.desk(tmp_path, reasoners=[ModelReasoner(caller), FloorReasoner()])
    desk.clock = lambda: datetime(2026, 1, 1, tzinfo=UTC)
    turn = start(desk.graph(None), "cost-3", STEEL, AS_OF)
    cost = turn.record["cost"] if turn.record else {}
    assert cost["shadow_usd"] is None
    assert "has no price for groq" in cost["note"]
