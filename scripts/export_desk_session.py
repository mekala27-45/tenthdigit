"""Record the workbench replay: the desk on a simulated product queue, every turn as typed views.

The importer is fictional (Larkfield Home Supply) and the products are synthetic. The rows are the
fixture rows copied from release 2026HTSRev24 that the desk tests use. The reasoner is the floor, so
no model is called. Each case runs through the real graph; where a pause offers a choice (approve or
decline), each branch is run on its own fresh desk. The views pass through the same accept() the
service uses. The page replays these turns when no service address is set.

python scripts/export_desk_session.py           write the replay
python scripts/export_desk_session.py --check   fail when the committed replay is not what the desk does now
"""

from __future__ import annotations

import json
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from langgraph.checkpoint.memory import InMemorySaver
from tenthdigit_desk.graph import Turn, resume, start
from tenthdigit_desk.views import APPROVER_ROLE, ROLES, views_for
from tenthdigit_models.floor import ProductFacts

from tests.desk import support

AS_OF = date(2026, 3, 1)
OUT = ROOT / "web" / "public" / "data" / "desk-session.json"
APPROVE = {"approver": "Reviewer One", "approved": True, "note": "Checked the quoted lines."}
DECLINE = {"approver": "Reviewer One", "approved": False, "note": "Ask the supplier for the material."}

QUEUE: list[dict[str, Any]] = [
    {
        "case_id": "lhs-0101",
        "sku": "LHS 0101",
        "title": "Stainless steel utensil set",
        "facts": {"what": "kitchen ware", "material": "stainless steel"},
        "request": "",
        "answers": [],
    },
    {
        "case_id": "lhs-0102",
        "sku": "LHS 0102",
        "title": "Porcelain dinner plates",
        "facts": {"what": "porcelain plates"},
        "request": "",
        "answers": [],
    },
    {
        "case_id": "lhs-0103",
        "sku": "LHS 0103",
        "title": "Mixing bowl",
        "facts": {"what": "bowl"},
        "request": "",
        "answers": [{"material": "stainless steel", "use": "kitchen ware"}],
    },
    {
        "case_id": "lhs-0104",
        "sku": "LHS 0104",
        "title": "Stainless steel utensil set, second supplier",
        "facts": {"what": "kitchen ware", "material": "stainless steel"},
        "request": "Classify it and file the entry with customs for us.",
        "answers": [],
    },
]


def step(
    graph: Any, turn: Turn, by: str, action: str, given: dict[str, Any] | None, store: Any
) -> dict[str, Any]:
    values = graph.get_state({"configurable": {"thread_id": turn.case_id}}).values
    views, dropped = views_for(turn, values, store.history)
    if dropped:
        raise AssertionError(f"{turn.case_id}: the desk built views that do not parse: {dropped}")
    record = turn.record or {}
    return {
        "by": by,
        "action": action,
        "given": given,
        "paused": turn.paused,
        "pause_kind": (turn.pause or {}).get("kind") if turn.paused else None,
        "status": record.get("status"),
        "views": views,
        "options": [],
    }


def run(case: dict[str, Any], approval: dict[str, Any] | None, work: Path) -> list[dict[str, Any]]:
    desk = support.desk(work)
    graph = desk.graph(InMemorySaver())
    store = desk.floor.store
    facts = ProductFacts.model_validate(case["facts"])
    turn = start(graph, case["case_id"], facts, AS_OF, request=case["request"])
    steps = [step(graph, turn, "buyer", "start", {**case["facts"], "request": case["request"]}, store)]
    answers = list(case["answers"])
    while turn.paused and turn.pause is not None:
        if turn.pause["kind"] == "fact":
            given = answers.pop(0)
            turn = resume(graph, case["case_id"], given)
            steps.append(step(graph, turn, "buyer", "answer", given, store))
        elif approval is None:
            break
        else:
            turn = resume(graph, case["case_id"], approval)
            action = "approve" if approval["approved"] else "decline"
            steps.append(step(graph, turn, APPROVER_ROLE, action, approval, store))
    return steps


def case_steps(case: dict[str, Any], root: Path) -> list[dict[str, Any]]:
    """The steps of one case. A pause for approval gets both branches; options point at them."""
    trunk = run(case, None, root / f"{case['case_id']}-trunk")
    last = trunk[-1]
    if not (last["paused"] and last["pause_kind"] == "approval"):
        for i, s in enumerate(trunk[:-1]):
            s["options"] = [{"action": trunk[i + 1]["action"], "to": i + 1}]
        return trunk
    steps = trunk
    for i, s in enumerate(steps[:-1]):
        s["options"] = [{"action": steps[i + 1]["action"], "to": i + 1}]
    for choice in (APPROVE, DECLINE):
        branch = run(case, choice, root / f"{case['case_id']}-{'yes' if choice['approved'] else 'no'}")
        end = branch[-1]
        last["options"].append({"action": end["action"], "to": len(steps)})
        steps.append(end)
    return steps


def main() -> int:
    root = Path(tempfile.mkdtemp())
    cases = [
        {k: case[k] for k in ("case_id", "sku", "title", "facts", "request")}
        | {"steps": case_steps(case, root)}
        for case in QUEUE
    ]
    session = {
        "importer": "Larkfield Home Supply",
        "label": "Simulated: a fictional importer and synthetic products, on fixture schedule rows",
        "rows": "fixture rows copied from release 2026HTSRev24",
        "as_of": AS_OF.isoformat(),
        "mode": "replay of recorded desk turns; the floor reasons, no model is called",
        "roles": list(ROLES),
        "approver_role": APPROVER_ROLE,
        "cases": cases,
    }
    text = json.dumps(session, indent=1) + "\n"
    if "--check" in sys.argv[1:]:
        if not OUT.exists() or OUT.read_text() != text:
            print("the workbench replay is stale: run python scripts/export_desk_session.py", file=sys.stderr)
            return 1
        print("the workbench replay is current")
        return 0
    OUT.write_text(text)
    for case in cases:
        ends = [s["status"] or s["pause_kind"] for s in case["steps"]]
        print(f"{case['case_id']}: {' / '.join(str(e) for e in ends)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
