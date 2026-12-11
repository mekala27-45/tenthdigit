"""What a provider failure costs: timeouts and dropped connections are retried up to a limit, every
attempt is counted against the day's budget, and a spent budget stops the retries."""

from __future__ import annotations

from pathlib import Path

import pytest
from langchain_core.messages import HumanMessage
from tenthdigit_providers import registry
from tenthdigit_providers.cassettes import Store
from tenthdigit_providers.ledger import BudgetSpent, Ledger
from tenthdigit_providers.models import ModelCaller, ProviderFailed
from tenthdigit_providers.registry import Provider

from tests.fakes import Flaky

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(autouse=True)
def record(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TENTHDIGIT_CASSETTES", "record")


def groq(**changes: object) -> Provider:
    base = next(p for p in registry.load() if p.name == "groq")
    return base.model_copy(update={"timeout_seconds": 0.05, **changes})


def caller(provider: Provider, fake: Flaky, ledger: Ledger, tmp_path: Path) -> ModelCaller:
    return ModelCaller(provider, ledger, Store(tmp_path), "h", "t", factory=lambda p: fake)


async def test_a_timeout_is_retried_once_and_both_attempts_are_counted(tmp_path: Path) -> None:
    ledger = Ledger.memory()
    c = caller(groq(), Flaky(failures=["slow"]), ledger, tmp_path)
    message = await c([HumanMessage("q")], [])
    assert message.content == "done" and c.attempts == 2 and ledger.used("groq") == 2


async def test_the_retry_limit_stops_and_names_the_last_error(tmp_path: Path) -> None:
    ledger = Ledger.memory()
    c = caller(groq(max_attempts=2), Flaky(failures=["drop", "slow", "drop"]), ledger, tmp_path)
    with pytest.raises(ProviderFailed, match="2 times") as failed:
        await c([HumanMessage("q")], [])
    assert "no answer within" in str(failed.value) and ledger.used("groq") == 2
    assert not list(tmp_path.rglob("*.json")), "a failed call leaves no cassette"


async def test_a_spent_budget_stops_the_retries(tmp_path: Path) -> None:
    ledger = Ledger.memory()
    c = caller(groq(daily_budget=1), Flaky(failures=["slow"]), ledger, tmp_path)
    with pytest.raises(BudgetSpent):
        await c([HumanMessage("q")], [])
    assert ledger.used("groq") == 1


async def test_a_structured_call_takes_the_same_retry_path(tmp_path: Path) -> None:
    from pydantic import BaseModel

    class Answer(BaseModel):
        code: str

    ledger = Ledger.memory()
    fake = Flaky(answers=[{"code": "9403.60.80"}])
    c = caller(groq(), fake, ledger, tmp_path)
    assert await c.structured([HumanMessage("q")], Answer) == {"code": "9403.60.80"}
    assert ledger.used("groq") == 1


def test_the_registry_bounds_the_timeout_and_the_attempts() -> None:
    with pytest.raises(ValueError):
        groq().model_validate({**groq().model_dump(), "max_attempts": 9})
    for p in registry.load():
        assert 0 < p.timeout_seconds <= 120 and 1 <= p.max_attempts <= 3
