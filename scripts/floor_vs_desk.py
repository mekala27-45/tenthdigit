"""Floor against desk on the same rows: what the desk's questions, approvals and refusals buy.

The floor answers every row with its first candidate. The desk runs the full graph on the same facts
and ends a first turn in one of four ways: it decides on its own, it routes a decision to a person,
it asks for a fact, or it refuses. Nobody answers or approves here, so a question stays a question.
The comparison scores the floor on every row, and the desk on the rows it decided, and it scores the
floor on each desk outcome, which shows whether the desk holds back the rows the floor gets wrong.

The rows are HSCodeComp products whose label falls under a heading of the six goods families, the
transfer track the models never train on. Two inputs are run: the product text alone, and the name
with material and use taken from the row's own attributes, the way an importer's catalog would fill
the form. The reasoner chain is
the floor until a model key and recordings exist, so this run measures the desk's checks, not a
hosted model.

python scripts/floor_vs_desk.py [--as-of 2026-12-08] [--limit 0]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from langgraph.checkpoint.memory import InMemorySaver
from tenthdigit_bench import leakage, metrics
from tenthdigit_bench.records import Precedent
from tenthdigit_core.manifest import ManifestBuilder
from tenthdigit_desk.graph import Desk, DeskConfig, start
from tenthdigit_desk.memory import Memory
from tenthdigit_models.floor import Floor, FloorConfig, ProductFacts
from tenthdigit_precedents.adapters import hscodecomp
from tenthdigit_schedule.store import Store
from tenthdigit_skills.catalog import Catalog

DATA = ROOT / "data" / "raw" / "datasets" / "hscodecomp__data__test_data.jsonl"
STORE = ROOT / "data" / "stores" / "schedule"
OUT = ROOT / "results" / "bench" / "floor_vs_desk.json"
PART = ROOT / "results" / "parts" / "floor_vs_desk.json"
LEVELS = (4, 6, 10)
OUTCOMES = ("decided", "to a person", "asked", "refused")


@dataclass(frozen=True)
class Row:
    row_id: str
    truth: str
    floor: str | None
    outcome: str
    desk: str | None
    reason: str | None


def family_headings(catalog: Catalog) -> set[str]:
    return {
        h
        for name, skill in catalog.skills.items()
        if skill.meta.kind == "family"
        for h in skill.meta.headings
    }


def in_families(rows: Iterable[Precedent], headings: set[str]) -> list[Precedent]:
    return [p for p in rows if p.code[:4] in headings]


def text_only(row: Precedent, raw: dict[str, Any]) -> ProductFacts:
    """The product text as what, and nothing else."""
    del raw
    return ProductFacts(what=row.description[:400])


def fielded(row: Precedent, raw: dict[str, Any]) -> ProductFacts:
    """The product name and its categories as what, and material and use from the attributes when the
    row names them. Brand and model fields are never read. A field that names the row's own code is
    cleared, the same way the text is."""
    attributes: dict[str, Any] = {}
    text = raw.get("product_attributes")
    if isinstance(text, str) and text.strip():
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            parsed = {}
        if isinstance(parsed, dict):
            attributes = {str(k).strip().lower(): str(v).strip() for k, v in parsed.items()}
    categories = [str(raw.get(f"cate_lv{i}_desc") or "").strip() for i in range(1, 6)]
    name = str(raw.get("product_name") or "").strip()
    what = ". ".join(x for x in [name, " > ".join(c for c in dict.fromkeys(categories) if c)] if x)

    def clean(value: str, limit: int) -> str:
        for pattern in leakage.code_patterns(row.code):
            value = pattern.sub(" ", value)
        value = " ".join(value.split())
        return "" if "null" in value.lower() else value[:limit]

    return ProductFacts(
        what=clean(what, 400) or "product",
        material=clean(attributes.get("material", ""), 200),
        use=clean(attributes.get("use", ""), 200),
    )


VARIANTS: dict[str, Callable[[Precedent, dict[str, Any]], ProductFacts]] = {
    "text_only": text_only,
    "fields_from_attributes": fielded,
}


def run_row(desk_graph: Any, row: Precedent, facts: ProductFacts, as_of: date) -> Row:
    case = "row-" + "".join(c if c.isalnum() else "-" for c in row.row_id.lower())[-36:]
    turn = start(desk_graph, case, facts, as_of)
    values = desk_graph.get_state({"configurable": {"thread_id": case}}).values
    candidates = (values.get("floor") or {}).get("candidates", [])
    floor_top = candidates[0]["code"] if candidates else None
    if turn.paused and turn.pause is not None:
        if turn.pause.get("kind") == "approval":
            code = (turn.pause.get("decision") or {}).get("code")
            return Row(row.row_id, row.code, floor_top, "to a person", code, None)
        return Row(row.row_id, row.code, floor_top, "asked", None, None)
    decision = (turn.record or {}).get("decision") or {}
    if (turn.record or {}).get("status") == "accepted" and decision.get("code"):
        return Row(row.row_id, row.code, floor_top, "decided", decision["code"], None)
    return Row(row.row_id, row.code, floor_top, "refused", None, decision.get("reason"))


def _hit(code: str | None, truth: str, level: int) -> float:
    return float(code is not None and len(truth) >= level and code[:level] == truth[:level])


def _estimates(rows: list[Row], pick: Callable[[Row], str | None]) -> dict[str, Any]:
    if not rows:
        return {"rows": 0}
    out: dict[str, Any] = {"rows": len(rows)}
    for level in LEVELS:
        out[f"exact_{level}"] = vars(metrics.bootstrap([_hit(pick(r), r.truth, level) for r in rows]))
    return out


def summarize(rows: list[Row]) -> dict[str, Any]:
    by = {o: [r for r in rows if r.outcome == o] for o in OUTCOMES}
    decided = by["decided"]
    return {
        "rows": len(rows),
        "outcomes": {o: len(by[o]) for o in OUTCOMES},
        "refusal_reasons": dict(Counter(r.reason for r in by["refused"] if r.reason)),
        "floor_on_all_rows": _estimates(rows, lambda r: r.floor),
        "desk_alone": {
            "coverage": vars(metrics.bootstrap([float(r.outcome == "decided") for r in rows])),
            "on_its_decided_rows": _estimates(decided, lambda r: r.desk),
            "right_and_on_its_own_over_all_rows": {
                f"exact_{level}": vars(
                    metrics.bootstrap(
                        [float(r.outcome == "decided") * _hit(r.desk, r.truth, level) for r in rows]
                    )
                )
                for level in LEVELS
            },
        },
        "desk_proposals_routed_to_a_person": _estimates(by["to a person"], lambda r: r.desk),
        "floor_by_desk_outcome": {o: _estimates(by[o], lambda r: r.floor) for o in OUTCOMES},
    }


def compare(rows: list[tuple[Precedent, ProductFacts]], desk: Desk, as_of: date) -> tuple[list[Row], float]:
    graph = desk.graph(InMemorySaver())
    started = time.perf_counter()
    out = [run_row(graph, row, facts, as_of) for row, facts in rows]
    ms = (time.perf_counter() - started) * 1000 / max(len(rows), 1)
    return out, ms


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", default=date.today().isoformat())
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    as_of = date.fromisoformat(args.as_of)

    raw = [json.loads(line) for line in DATA.read_text(encoding="utf-8").splitlines() if line.strip()]
    track = [leakage.strip_own_code(p) for p in hscodecomp(raw)]
    catalog = Catalog(ROOT / "skills", ROOT / "results" / "skills" / "evals.json")
    headings = family_headings(catalog)
    chosen = [(p, r) for p, r in zip(track, raw, strict=True) if p.code[:4] in headings]
    if args.limit:
        chosen = chosen[: args.limit]
    floor = Floor(store=Store(STORE), config=FloorConfig.load(ROOT / "config" / "floor.json"))
    variants: dict[str, Any] = {}
    reasoners: list[str] = []
    for name, make in VARIANTS.items():
        desk = Desk(
            floor=floor,
            catalog=catalog,
            config=DeskConfig.load(ROOT / "config" / "desk.json"),
            memory=Memory(Path(tempfile.mkdtemp()) / "memory.json"),
        )
        reasoners = [r.name for r in desk.reasoners]
        facts = [(p, make(p, r)) for p, r in chosen]
        rows, ms = compare(facts, desk, as_of)
        variants[name] = {
            "rows_with_material": sum(bool(f.material) for _, f in facts),
            "rows_with_use": sum(bool(f.use) for _, f in facts),
            "ms_per_row": round(ms, 1),
            **summarize(rows),
        }
    result = {
        "dataset": "HSCodeComp, the transfer track",
        "selection": "rows whose label falls under a heading of the six goods families",
        "as_of": as_of.isoformat(),
        "variants_note": (
            "text_only gives the product text as what; fields_from_attributes gives the name and "
            "categories as what, and material and use from the row's own attributes when it names them"
        ),
        "reasoners": reasoners,
        "reasoner_note": "the floor only: no model key and no recordings, so no hosted model ran",
        "nobody_answers": "a question or an approval pause ends the row; nobody answers or approves",
        "time_note": "mean wall time per row on the runner, graph and floor included",
        "rows": len(chosen),
        "variants": variants,
        "workflow_run": os.environ.get("GITHUB_RUN_ID"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    write_part(result)
    print(json.dumps({k: {"outcomes": v["outcomes"]} for k, v in variants.items()}, indent=1))
    return 0


def write_part(result: dict[str, Any]) -> None:
    b = ManifestBuilder(result["as_of"])
    common = {"origin": "scripts/floor_vs_desk.py", "source": "hscodecomp"}
    population = "HSCodeComp products under the six goods families"
    b.value("fvd.rows", result["rows"], "int", population=population, **common)
    for variant, v in result["variants"].items():
        key = f"fvd.{variant}"
        for outcome, count in v["outcomes"].items():
            b.value(f"{key}.{outcome.replace(' ', '_')}", count, "int", population=population, **common)
        b.value(
            f"{key}.coverage", v["desk_alone"]["coverage"]["value"], "pct1", population=population, **common
        )
        for level in (4, 6):
            floor = v["floor_on_all_rows"][f"exact_{level}"]["value"]
            b.value(f"{key}.floor.exact{level}", floor, "pct1", population=population, **common)
            decided = v["desk_alone"]["on_its_decided_rows"].get(f"exact_{level}")
            b.value(
                f"{key}.desk.decided.exact{level}",
                decided["value"] if decided else None,
                "pct1",
                population="the rows the desk decided on its own",
                **common,
            )
    PART.parent.mkdir(parents=True, exist_ok=True)
    PART.write_text(b.build().model_dump_json(indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
