"""Write the trace viewer's data, web/public/data/traces.json, from the Parquet spans of a desk run.

One entry per trace: the case it belongs to, the status it ended on, and its spans in start order
with their depth, start offset and duration in milliseconds, already formatted as the page shows
them. Only the attributes the viewer names are kept: the operation, the tool, the reasoner, the
model and token counts, the verdict and the outcome. Spans carry no product or decision text, and
the identifier scan reads the Parquet file before this runs.

python scripts/export_traces.py [results/traces/desk-demo.parquet]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results" / "traces" / "desk-demo.parquet"
OUT = ROOT / "web" / "public" / "data" / "traces.json"
SHOWN = {
    "gen_ai.operation.name": "operation",
    "gen_ai.tool.name": "tool",
    "gen_ai.provider.name": "provider",
    "gen_ai.request.model": "model",
    "gen_ai.usage.input_tokens": "input tokens",
    "gen_ai.usage.output_tokens": "output tokens",
    "tenthdigit.reasoner": "reasoner",
    "tenthdigit.outcome": "outcome",
    "tenthdigit.verify.verdict": "verdict",
    "tenthdigit.skill": "skill",
    "tenthdigit.recall": "house precedent",
    "tenthdigit.paused": "paused for",
    "tenthdigit.status": "status",
    "tenthdigit.cassette": "cassette",
}


def ms(ns: int) -> str:
    return f"{ns / 1_000_000:.1f}"


def depth_of(span: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> int:
    depth = 0
    parent = span["parent_id"]
    while parent in by_id:
        depth += 1
        parent = by_id[parent]["parent_id"]
    return depth


def traces(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(row["trace_id"], []).append(row)
    out = []
    for trace_id, spans in grouped.items():
        spans.sort(key=lambda r: (r["start_ns"], r["span_id"]))
        by_id = {s["span_id"]: s for s in spans}
        origin = spans[0]["start_ns"]
        agents = [s for s in spans if s["name"] == "invoke_agent desk"]
        last = agents[-1]["attributes"] if agents else {}
        out.append(
            {
                "trace_id": trace_id[:16],
                "case": (agents[0]["attributes"] or {}).get("gen_ai.conversation.id") if agents else None,
                "status": last.get("tenthdigit.status") or f"paused for {last.get('tenthdigit.paused')}",
                "turns": str(len(agents)),
                "spans": [
                    {
                        "name": s["name"],
                        "depth": depth_of(s, by_id),
                        "start_ms": ms(s["start_ns"] - origin),
                        "duration_ms": ms(s["end_ns"] - s["start_ns"]),
                        "start_fraction": 0.0,
                        "width_fraction": 0.0,
                        "status": s["status"],
                        "details": {
                            label: str(s["attributes"][key])
                            for key, label in SHOWN.items()
                            if s["attributes"].get(key) not in (None, "")
                        },
                    }
                    for s in spans
                ],
            }
        )
        # The bars are drawn per turn, because a resumed turn can start hours after the first. A span
        # belongs to the turn of its nearest agent span.
        for agent in agents:
            members = [s for s in spans if _turn_of(s, by_id) is agent]
            begin = agent["start_ns"]
            width = max(max(s["end_ns"] for s in members) - begin, 1)
            for s in members:
                shown = out[-1]["spans"][spans.index(s)]
                shown["start_fraction"] = round((s["start_ns"] - begin) / width, 4)
                shown["width_fraction"] = round(max((s["end_ns"] - s["start_ns"]) / width, 0.005), 4)
    out.sort(key=lambda t: str(t["case"]))
    return out


def _turn_of(span: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    node: dict[str, Any] | None = span
    while node is not None:
        if node["name"] == "invoke_agent desk":
            return node
        node = by_id.get(node["parent_id"]) if node["parent_id"] else None
    return None


def main(argv: list[str]) -> int:
    import pyarrow.parquet as pq

    source = Path(argv[0]) if argv else SOURCE
    rows = pq.read_table(source).to_pylist()
    for row in rows:
        row["attributes"] = {k: v for k, v in (row["attributes"] or {}).items() if v is not None}
    data = {"source": str(source.relative_to(ROOT)), "traces": traces(rows)}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {len(data['traces'])} traces with {len(rows)} spans to {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
