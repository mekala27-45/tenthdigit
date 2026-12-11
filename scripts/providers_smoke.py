"""Exercise the provider layer with no key and no network, and write what happened.

The router is asked with no keys set and must choose the floor. A scripted model stands in for a
provider: one call is recorded as a cassette, the same call replays from it without touching the
budget, and a call that times out twice is refused after two counted attempts. No provider is called.

python scripts/providers_smoke.py   # writes results/providers/router.json
"""

from __future__ import annotations

import asyncio
import datetime as dt
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from langchain_core.messages import HumanMessage, SystemMessage
from tenthdigit_providers import registry
from tenthdigit_providers.cassettes import Store
from tenthdigit_providers.ledger import Ledger
from tenthdigit_providers.models import ModelCaller, ProviderFailed
from tenthdigit_providers.prices import PriceBook
from tenthdigit_providers.router import Router

from tests.fakes import Flaky

OUT = ROOT / "results" / "providers" / "router.json"


async def run() -> dict[str, object]:
    providers = registry.load()
    for p in providers:
        if p.key_env:
            os.environ.pop(p.key_env, None)
    choice = Router(providers, Ledger.memory()).choose()
    groq = next(p for p in providers if p.name == "groq")
    ledger = Ledger.memory()
    messages = [SystemMessage("Classify the product."), HumanMessage("a folding wooden chair")]
    with tempfile.TemporaryDirectory() as tmp:
        store = Store(Path(tmp))
        os.environ["TENTHDIGIT_CASSETTES"] = "record"
        recorder = ModelCaller(groq, ledger, store, "smoke", "t", factory=lambda p: Flaky())
        await recorder(messages, [])
        os.environ["TENTHDIGIT_CASSETTES"] = "replay"
        replayer = ModelCaller(groq, ledger, store, "smoke", "t", factory=lambda p: Flaky())
        await replayer(messages, [])
        used_after_replay = ledger.used("groq")
        os.environ["TENTHDIGIT_CASSETTES"] = "record"
        slow = groq.model_copy(update={"timeout_seconds": 0.05})
        flaky = Flaky(failures=["slow", "slow"])
        failing = ModelCaller(slow, ledger, store, "smoke", "t", factory=lambda p: flaky)
        refused = ""
        try:
            await failing([HumanMessage("another product")], [])
        except ProviderFailed as err:
            refused = str(err)
    book = PriceBook.load()
    return {
        "run_on": dt.date.today().isoformat(),
        "where": "a development session; no provider called, no key present",
        "providers_in_order": [p.name for p in providers],
        "choice_with_no_keys": {
            "provider": choice.provider.name,
            "skipped": [list(s) for s in choice.skipped],
        },
        "record_then_replay": {
            "recorded_calls": recorder.usage.calls - recorder.usage.cassette_hits,
            "replay_cassette_hits": replayer.usage.cassette_hits,
            "budget_used_after_both": used_after_replay,
        },
        "timeout_twice": {"attempts_counted": failing.attempts, "refusal": refused},
        "budget_used_total": ledger.used("groq"),
        "price_book": {
            "entries": len(book.prices),
            "primary": sum(1 for p in book.prices if p.verification == "primary"),
            "secondary": sum(1 for p in book.prices if p.verification == "secondary"),
        },
    }


def main() -> int:
    result = asyncio.run(run())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
