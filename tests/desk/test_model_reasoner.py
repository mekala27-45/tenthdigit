"""A model reasoner on the desk, through the real caller, cassette store and budget ledger. A scripted
chat model stands in for the provider. Replay is the default; a miss, a spent budget or a timeout
makes the model unavailable and the floor answers instead, and the record says which answered."""

from __future__ import annotations

import asyncio
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.runnables import RunnableLambda
from tenthdigit_desk.decision import Decision
from tenthdigit_desk.graph import start
from tenthdigit_desk.reasoners import FloorReasoner, ModelReasoner, Packet
from tenthdigit_models.floor import ProductFacts
from tenthdigit_providers import registry
from tenthdigit_providers.cassettes import Store
from tenthdigit_providers.ledger import Ledger
from tenthdigit_providers.models import ModelCaller
from tenthdigit_providers.registry import Provider

from tests.desk import support
from tests.fakes import Scripted

AS_OF = date(2026, 3, 1)
STEEL = ProductFacts(what="kitchen ware", material="stainless steel")


def groq(**changes: object) -> Provider:
    base = next(p for p in registry.load() if p.name == "groq")
    return base.model_copy(update={"timeout_seconds": 0.05, **changes})


class Slow(Scripted):
    """A provider that never answers within the timeout."""

    def with_structured_output(self, schema: Any, *, include_raw: bool = False, **kwargs: Any) -> Any:  # type: ignore[override]
        async def run(messages: list[BaseMessage]) -> dict[str, Any]:
            await asyncio.sleep(5)
            return {"raw": AIMessage(content=""), "parsed": None, "parsing_error": None}

        def never(messages: list[BaseMessage]) -> dict[str, Any]:
            raise AssertionError("the caller runs the async path")

        return RunnableLambda(never, afunc=run)


class Keep(FloorReasoner):
    """The floor, keeping each packet it is handed."""

    name = "keep"

    def __init__(self) -> None:
        self.seen: list[Packet] = []

    def __call__(self, packet: Packet) -> Decision:
        self.seen.append(packet)
        return super().__call__(packet)


def reasoners(provider: Provider, fake: Scripted, ledger: Ledger, store: Path) -> list[Any]:
    caller = ModelCaller(provider, ledger, Store(store), "desk-v1", "t", factory=lambda p: fake)
    return [ModelReasoner(caller), FloorReasoner()]


def floor_answer(tmp_path: Path) -> dict[str, Any]:
    """The decision the floor gives on this case, used as the scripted model's answer."""
    keep = Keep()
    start(support.desk(tmp_path / "probe", reasoners=[keep]).graph(None), "probe", STEEL, AS_OF)
    decision = FloorReasoner()(keep.seen[0]).model_dump()
    decision["explanation"] = "The lines under heading 7323 name household articles of stainless steel."
    decision["confidence"] = 0.9
    return decision


def test_a_replay_miss_falls_back_to_the_floor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TENTHDIGIT_CASSETTES", raising=False)
    ledger = Ledger.memory()
    fake = Scripted()
    desk = support.desk(tmp_path, reasoners=reasoners(groq(), fake, ledger, tmp_path / "cassettes"))
    turn = start(desk.graph(None), "miss", STEEL, AS_OF)
    assert turn.record is not None and turn.record["reasoner"] == "floor"
    assert "reason: groq unavailable, groq has no recording for this case and replay is on" in turn.events
    assert fake.seen == [] and ledger.used("groq") == 0


def test_a_spent_budget_falls_back_to_the_floor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TENTHDIGIT_CASSETTES", "record")
    ledger = Ledger.memory()
    provider = groq(daily_budget=1)
    fake = Scripted(answers=[floor_answer(tmp_path)])
    ModelCaller(provider, ledger, Store(tmp_path / "spend"), "x", "t").ledger.reserve(
        "groq", provider.model_id(), 1, "earlier", "t"
    )
    desk = support.desk(tmp_path, reasoners=reasoners(provider, fake, ledger, tmp_path / "cassettes"))
    turn = start(desk.graph(None), "spent", STEEL, AS_OF)
    assert turn.record is not None and turn.record["reasoner"] == "floor"
    assert "reason: groq unavailable, groq has spent its budget for today" in turn.events


def test_a_timeout_on_every_attempt_falls_back_to_the_floor(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TENTHDIGIT_CASSETTES", "record")
    ledger = Ledger.memory()
    desk = support.desk(tmp_path, reasoners=reasoners(groq(), Slow(), ledger, tmp_path / "cassettes"))
    turn = start(desk.graph(None), "slow", STEEL, AS_OF)
    assert turn.record is not None and turn.record["reasoner"] == "floor"
    assert any("no answer within 0.05 seconds" in e for e in turn.events)
    assert ledger.used("groq") == groq().max_attempts
    assert not list((tmp_path / "cassettes").rglob("*.json")), "a failed call leaves no cassette"


def test_a_recorded_answer_replays_offline_with_no_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cassettes = tmp_path / "cassettes"
    answer = floor_answer(tmp_path)

    monkeypatch.setenv("TENTHDIGIT_CASSETTES", "record")
    recorded = Scripted(answers=[answer])
    live = support.desk(tmp_path / "a", reasoners=reasoners(groq(), recorded, Ledger.memory(), cassettes))
    first = start(live.graph(None), "rec", STEEL, AS_OF)
    assert first.record is not None and first.record["reasoner"] == "groq"
    assert first.record["status"] == "accepted" and len(recorded.seen) == 1

    monkeypatch.delenv("TENTHDIGIT_CASSETTES")
    ledger = Ledger.memory()
    offline = Scripted()
    replay = support.desk(tmp_path / "b", reasoners=reasoners(groq(), offline, ledger, cassettes))
    second = start(replay.graph(None), "rec", STEEL, AS_OF)
    assert second.record is not None and second.record["reasoner"] == "groq"
    assert second.record["decision"] == first.record["decision"]
    assert offline.seen == [] and ledger.used("groq") == 0


def test_an_answer_outside_the_schema_falls_back_to_the_floor(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TENTHDIGIT_CASSETTES", "record")
    fake = Scripted(answers=[{"outcome": "decide", "code": "not a code"}])
    desk = support.desk(tmp_path, reasoners=reasoners(groq(), fake, Ledger.memory(), tmp_path / "c"))
    turn = start(desk.graph(None), "bad", STEEL, AS_OF)
    assert turn.record is not None and turn.record["reasoner"] == "floor"
    assert "reason: groq unavailable, groq answered outside the decision schema" in turn.events
