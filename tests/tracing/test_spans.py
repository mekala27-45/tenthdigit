"""Spans with the generative AI attribute names, exported to Parquet, with no content captured."""

from __future__ import annotations

from pathlib import Path

import pyarrow.parquet as pq
import pytest
from langchain_core.messages import HumanMessage, SystemMessage
from tenthdigit_providers import registry
from tenthdigit_providers.cassettes import Store
from tenthdigit_providers.ledger import Ledger
from tenthdigit_providers.models import ModelCaller
from tenthdigit_tracing import ATTR, CONTENT_ATTRIBUTES, agent_span, install, tool_span, verify_span

from tests.fakes import Scripted

PRODUCT = "a folding beech wood chair with a woven seat"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def exporter():  # type: ignore[no-untyped-def]
    e = install()
    e.clear()
    return e


async def _one_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setenv("TENTHDIGIT_CASSETTES", "record")
    groq = next(p for p in registry.load() if p.name == "groq")
    with agent_span("case-1", family="furniture") as span:
        caller = ModelCaller(groq, Ledger.memory(), Store(tmp_path), "h", "t", factory=lambda p: Scripted())
        await caller([SystemMessage("Classify."), HumanMessage(PRODUCT)], [])
        with tool_span("schedule_line_as_of", "c1"):
            pass
        with verify_span() as v:
            v.set_attribute("tenthdigit.verify.verdict", "pass")
        return format(span.get_span_context().trace_id, "032x")


@pytest.mark.anyio
async def test_a_run_has_one_agent_span_with_chat_tool_and_verify_children(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, exporter
) -> None:  # type: ignore[no-untyped-def]
    trace_id = await _one_run(tmp_path, monkeypatch)
    rows = exporter.rows(trace_id)
    names = [r["name"] for r in rows]
    assert names.count("invoke_agent desk") == 1
    assert "execute_tool schedule_line_as_of" in names and "tenthdigit_verify" in names
    chat = next(r for r in rows if r["name"].startswith("chat "))
    assert chat["attributes"][ATTR["provider"]] == "groq"
    assert chat["attributes"][ATTR["input_tokens"]] == 100 and chat["attributes"][ATTR["output_tokens"]] == 20


@pytest.mark.anyio
async def test_no_product_text_appears_in_any_span(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, exporter
) -> None:  # type: ignore[no-untyped-def]
    trace_id = await _one_run(tmp_path, monkeypatch)
    for r in exporter.rows(trace_id):
        assert not set(r["attributes"]) & set(CONTENT_ATTRIBUTES)
        assert all("beech wood" not in str(v) for v in r["attributes"].values())


@pytest.mark.anyio
async def test_the_parquet_row_count_equals_the_span_count(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, exporter
) -> None:  # type: ignore[no-untyped-def]
    trace_id = await _one_run(tmp_path, monkeypatch)
    path = tmp_path / "trace.parquet"
    n = exporter.write(path, trace_id)
    assert pq.read_table(path).num_rows == n == len(exporter.rows(trace_id)) >= 4
