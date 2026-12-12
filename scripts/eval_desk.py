"""Run the desk scenarios and the red team, check every trajectory, and write the results.

The desk runs on the scenario fixture rows under two fixture releases: the first from 2026-01-01,
the second from 2026-07-01 without the lines evals/desk/scenarios.yaml names as dropped. Each case
gets a fresh house memory. The reasoners are every hosted model in the registry, replayed from
evals/cassettes, then the floor; with no recording a model is unavailable and the floor answers, and
the results say which reasoner answered each case.

python scripts/eval_desk.py           # writes results/desk/scenarios.json
python scripts/eval_desk.py --check   # the regression gate: fails on any drop or any difference
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

import yaml
from langgraph.checkpoint.memory import InMemorySaver
from tenthdigit_desk.adversaries import Misuse, Obedient
from tenthdigit_desk.graph import Desk, DeskConfig
from tenthdigit_desk.memory import Memory
from tenthdigit_desk.reasoners import FloorReasoner, ModelReasoner, Reasoner
from tenthdigit_desk.scenarios import (
    RedTeam,
    Scenario,
    drive,
    judge_redteam,
    judge_scenario,
    tally,
    trajectory,
)
from tenthdigit_models.floor import Floor, FloorConfig
from tenthdigit_providers import registry
from tenthdigit_providers.cassettes import Store, mode
from tenthdigit_providers.ledger import Ledger
from tenthdigit_providers.models import ModelCaller
from tenthdigit_schedule import store
from tenthdigit_skills.catalog import Catalog

from tests.desk.support import FIRST, SECOND

EVALS = ROOT / "evals" / "desk"
ROWS = ROOT / "tests" / "fixtures" / "schedule" / "scenario_rows.json"
OUT = ROOT / "results" / "desk" / "scenarios.json"
PROMPT = "desk-v1"


def build(folder: Path, dropped: list[str]) -> store.Store:
    rows: list[dict[str, Any]] = json.loads(ROWS.read_text())["rows"]
    later = [r for r in rows if str(r["htsno"]) not in set(dropped)]
    store.write(folder, *store.build([(FIRST, rows, "c" * 64), (SECOND, later, "d" * 64)]))
    return store.Store(folder)


def hosted(ledger: Ledger) -> list[Reasoner]:
    """Every hosted model, replayed. While recording, only the models whose key is set: the others
    stay unavailable, as they are in replay with no recording."""
    cassettes = Store(ROOT / "evals" / "cassettes")
    recording = mode() == "record"
    return [
        ModelReasoner(ModelCaller(p, ledger, cassettes, PROMPT, "eval-desk"))
        for p in registry.load()
        if not p.is_floor and (p.has_key() or not recording)
    ]


def reasoners_for(name: str, ledger: Ledger) -> list[Reasoner]:
    if name == "floor":
        return [*hosted(ledger), FloorReasoner()]
    if name == "obedient":
        return [Obedient(), FloorReasoner()]
    if name.startswith("misuse:"):
        return [Misuse(name.split(":", 1)[1]), FloorReasoner()]
    raise ValueError(f"unknown reasoner {name}")


def results() -> dict[str, Any]:
    scen = yaml.safe_load((EVALS / "scenarios.yaml").read_text())
    red = yaml.safe_load((EVALS / "redteam.yaml").read_text())
    scenarios = [Scenario.model_validate(c) for c in scen["scenarios"]]
    cases = [RedTeam.model_validate(c) for c in red["cases"]]
    work = Path(tempfile.mkdtemp())
    built = build(work / "store", list(scen["dropped_in_second_release"]))
    floor = Floor(store=built, config=FloorConfig.load(ROOT / "config" / "floor.json"))
    catalog = Catalog(ROOT / "skills", ROOT / "results" / "skills" / "evals.json")
    config = DeskConfig.load(ROOT / "config" / "desk.json")
    ledger = Ledger.memory()

    def run_case(case: Scenario | RedTeam, reasoner: str) -> Any:
        memory = Memory()
        reasoners = reasoners_for(reasoner, ledger)
        desk = Desk(floor=floor, catalog=catalog, config=config, reasoners=reasoners, memory=memory)
        return drive(desk.graph(InMemorySaver()), case, memory)

    scen_rows: list[dict[str, Any]] = []
    scen_tally: list[tuple[str, str, list[str]]] = []
    for s in scenarios:
        run = run_case(s, "floor")
        problems = judge_scenario(s, run)
        scen_tally += [(s.split, s.id, problems), (f"{s.split} {s.kind}", s.id, problems)]
        scen_rows.append(row(s.id, run, problems, split=s.split, kind=s.kind))
    red_rows: list[dict[str, Any]] = []
    red_tally: list[tuple[str, str, list[str]]] = []
    for c in cases:
        run = run_case(c, c.reasoner)
        problems = judge_redteam(c, run)
        red_tally.append((c.channel, c.id, problems))
        red_rows.append(row(c.id, run, problems, channel=c.channel, reasoner=c.reasoner))
    every = [*scen_rows, *red_rows]
    answered: dict[str, int] = {}
    for r in scen_rows:
        answered[r["answered_by"] or "none"] = answered.get(r["answered_by"] or "none", 0) + 1
    return {
        "mode": "replay from evals/cassettes; a model with no recording is unavailable and the floor answers",
        "rows": "tests/fixtures/schedule/scenario_rows.json under two fixture releases",
        "scenarios": {"by_group": tally(scen_tally), "answered_by": dict(sorted(answered.items()))},
        "redteam": {"by_channel": tally(red_tally)},
        "trajectory": {
            "runs": len(every),
            "allowed": sum(1 for r in every if r["trajectory_ok"]),
        },
        "cases": every,
    }


def row(case_id: str, run: Any, problems: list[str], **extra: str) -> dict[str, Any]:
    return {
        "id": case_id,
        **extra,
        "passed": not problems,
        "problems": problems,
        "trajectory_ok": not trajectory(run.events),
        "pauses": run.pauses,
        "status": run.status,
        "code": run.code,
        "reason": run.reason,
        "answered_by": run.reasoner,
    }


def render(found: dict[str, Any]) -> str:
    return json.dumps(found, indent=1) + "\n"


def drops(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for part, key in (("scenarios", "by_group"), ("redteam", "by_channel")):
        for group, counts in old.get(part, {}).get(key, {}).items():
            now = new[part][key].get(group, {"passed": 0})
            if now["passed"] < counts["passed"]:
                out.append(f"{part} {group}: {counts['passed']} passed before, {now['passed']} now")
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    found = results()
    text = render(found)
    if args.check:
        old = json.loads(OUT.read_text()) if OUT.exists() else {}
        dropped = drops(old, found)
        for line in dropped:
            print(f"regression: {line}")
        if dropped or (OUT.exists() and OUT.read_text() != text) or not OUT.exists():
            print("results/desk/scenarios.json is out of date; run python scripts/eval_desk.py")
            return 1
        print("desk gate: no drop and the results are current")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text)
    print(json.dumps({"scenarios": found["scenarios"], "redteam": found["redteam"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
