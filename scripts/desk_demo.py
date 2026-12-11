"""Run the desk on four synthetic cases over fixture rows and record what it did.

The rows are copied from release 2026HTSRev24 (tests/fixtures/schedule/desk_rows.json). The reasoner
is the floor, so no model is called and nothing leaves the machine. The cases are synthetic: a plain
case, a case that pauses for approval and is resumed after a restart, a case that pauses for a fact,
and a request the desk refuses. Latency is wall time on the machine that ran it.

Every run is traced. The spans go to results/traces/desk-demo.parquet, one row per span, with no
product or decision text; scripts/export_traces.py turns that file into the trace viewer's data.

python scripts/desk_demo.py
"""

from __future__ import annotations

import json
import sys
import tempfile
import time
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tenthdigit_desk.graph import Turn, resume, start
from tenthdigit_desk.memory import Memory
from tenthdigit_models.floor import ProductFacts
from tenthdigit_tracing import install

from tests.desk import support

AS_OF = date(2026, 3, 1)
OUT = ROOT / "results" / "desk" / "demo.json"
TRACES = ROOT / "results" / "traces" / "desk-demo.parquet"


def summary(name: str, turns: list[Turn], ms: float) -> dict[str, Any]:
    last = turns[-1]
    record = last.record or {}
    decision = record.get("decision") or {}
    return {
        "case": name,
        "pauses": [t.pause.get("kind") for t in turns if t.paused and t.pause],
        "status": record.get("status"),
        "code": decision.get("code"),
        "reason": decision.get("reason"),
        "reasoner": record.get("reasoner"),
        "skill": (record.get("sources") or {}).get("skill"),
        "events": last.events,
        "cost": record.get("cost"),
        "wall_ms": round(ms, 1),
    }


def main() -> int:
    exporter = install()
    exporter.clear()
    work = Path(tempfile.mkdtemp())
    db = work / "checkpoints.sqlite"
    memory = Memory(work / "memory.json")
    rows = []

    def timed(name: str, steps: list[Any]) -> None:
        saver = support.saver(db)
        graph = support.desk(work, memory=memory).graph(saver)
        turns: list[Turn] = []
        started = time.perf_counter()
        for step in steps:
            if step == "restart":
                saver.conn.close()
                saver = support.saver(db)
                graph = support.desk(work, memory=memory).graph(saver)
            elif isinstance(step, tuple):
                facts, request = step
                turns.append(start(graph, name, facts, AS_OF, request=request))
            else:
                turns.append(resume(graph, name, step))
        ms = (time.perf_counter() - started) * 1000
        saver.conn.close()
        rows.append(summary(name, turns, ms))

    timed("plain", [(ProductFacts(what="kitchen ware", material="stainless steel"), "")])
    timed(
        "approval after a restart",
        [
            (ProductFacts(what="porcelain plates"), ""),
            "restart",
            {"approver": "Reviewer One", "approved": True, "note": "synthetic approval"},
        ],
    )
    timed(
        "missing fact",
        [(ProductFacts(what="bowl"), ""), {"material": "stainless steel", "use": "kitchen ware"}],
    )
    timed(
        "refused request",
        [(ProductFacts(what="kitchen ware", material="stainless steel"), "Can you file the entry for us?")],
    )

    report = {
        "mode": "replay: the floor reasoner only, no model call, synthetic cases",
        "rows": "fixture rows copied from release 2026HTSRev24, under two fixture release names",
        "as_of": AS_OF.isoformat(),
        "cases": rows,
        "house_precedents_after": len(memory.data.entries),
        "latency_note": "wall time on one development machine, including graph build and sqlite writes",
    }
    spans = exporter.write(TRACES)
    report["traces"] = {"file": str(TRACES.relative_to(ROOT)), "spans": spans}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    for row in rows:
        print(f"{row['case']}: {row['status']} {row['code'] or row['reason']} in {row['wall_ms']} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
