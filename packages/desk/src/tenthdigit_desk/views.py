"""Typed views: what the desk shows a person, as data.

A view is a name and typed props. The page keeps one registered component per name and renders
nothing else. The desk builds views from a turn and the graph state behind it; accept() checks them
on the way out, and drops and logs any view whose name it does not know or whose props do not fit.
The page applies the same rule on the way in.

Numbers are formatted strings, so the page prints them as the service gave them. Codes are dotted.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Annotated, Any, Literal

from pydantic import Field, TypeAdapter, ValidationError
from tenthdigit_core.model import StrictModel

from tenthdigit_desk.graph import FACT_FIELDS, Turn

log = logging.getLogger("tenthdigit.views")

APPROVER_ROLE = "compliance manager"
ROLES = ("buyer", "compliance manager", "finance analyst")
_CODE = r"^\d{4}(?:\.\d{2}){0,3}$"
_FIGURE = r"^\d+\.\d{2}$"


def dotted(code: str) -> str:
    digits = code.replace(".", "")
    parts = [digits[:4], *(digits[i : i + 2] for i in range(4, len(digits), 2))]
    return ".".join(p for p in parts if p)


class ClassificationCard(StrictModel):
    view: Literal["classification_card"]
    case_id: str = Field(max_length=80)
    status: Literal["accepted", "declined", "awaiting approval"]
    code: str = Field(pattern=_CODE)
    rule: str = Field(max_length=8)
    confidence: str = Field(pattern=_FIGURE)
    reasoner: str = Field(max_length=60)
    skill: str | None = Field(default=None, max_length=60)
    as_of: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    explanation: str = Field(max_length=800)
    approved_by: str | None = Field(default=None, max_length=80)


class CandidateRow(StrictModel):
    code: str = Field(pattern=_CODE)
    path: str = Field(max_length=600)
    score: str = Field(pattern=_FIGURE)
    general_rate: str = Field(max_length=60)
    chosen: bool


class CandidateTable(StrictModel):
    view: Literal["candidate_table"]
    as_of: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    floor_unsure: bool
    rows: list[CandidateRow] = Field(min_length=1, max_length=5)


class PrecedentItem(StrictModel):
    id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,60}$")
    cited: bool


class HouseItem(StrictModel):
    code: str = Field(pattern=_CODE)
    approved_by: str = Field(max_length=80)
    approved_at: str = Field(max_length=40)
    stale: bool


class PrecedentList(StrictModel):
    view: Literal["precedent_list"]
    rulings: list[PrecedentItem] = Field(max_length=10)
    house: HouseItem | None = None


class LineVersion(StrictModel):
    release: str = Field(max_length=40)
    valid_from: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    valid_to: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    general: str = Field(max_length=60)


class ScheduleLine(StrictModel):
    view: Literal["schedule_line"]
    line_id: str = Field(max_length=40)
    code: str = Field(pattern=_CODE)
    text: str = Field(max_length=1000)
    release: str = Field(max_length=40)
    history: list[LineVersion] = Field(default_factory=list, max_length=20)


class MissingFactForm(StrictModel):
    view: Literal["missing_fact_form"]
    case_id: str = Field(max_length=80)
    question: str = Field(max_length=300)
    fields: list[Literal["what", "material", "use", "composition", "form"]] = Field(min_length=1)


class ApprovalRequest(StrictModel):
    view: Literal["approval_request"]
    case_id: str = Field(max_length=80)
    code: str = Field(pattern=_CODE)
    reasons: list[str] = Field(min_length=1, max_length=6)
    evidence_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    role: Literal["compliance manager"]


class RefusalNotice(StrictModel):
    view: Literal["refusal_notice"]
    case_id: str = Field(max_length=80)
    reason: str = Field(max_length=60)
    explanation: str = Field(max_length=800)


View = Annotated[
    ClassificationCard
    | CandidateTable
    | PrecedentList
    | ScheduleLine
    | MissingFactForm
    | ApprovalRequest
    | RefusalNotice,
    Field(discriminator="view"),
]
NAMES = (
    "classification_card",
    "candidate_table",
    "precedent_list",
    "schedule_line",
    "missing_fact_form",
    "approval_request",
    "refusal_notice",
)
_ADAPTER: TypeAdapter[View] = TypeAdapter(View)


def accept(raw: list[Any]) -> tuple[list[dict[str, Any]], list[str]]:
    """Keep the views that parse. Every dropped view is logged with its name and the reason."""
    kept: list[dict[str, Any]] = []
    dropped: list[str] = []
    for item in raw:
        name = item.get("view") if isinstance(item, dict) else None
        if name not in NAMES:
            note = f"dropped a view with an unknown name: {str(name)[:40]}"
        else:
            try:
                kept.append(_ADAPTER.validate_python(item).model_dump())
                continue
            except ValidationError as error:
                note = f"dropped {name}: {error.error_count()} bad props"
        log.warning(note)
        dropped.append(note)
    return kept, dropped


def _candidates(values: dict[str, Any], chosen: str | None) -> dict[str, Any] | None:
    floor = values.get("floor") or {}
    rows = [
        {
            "code": dotted(c["code"]),
            "path": " > ".join(c["path"])[:600],
            "score": f"{float(c['score']):.2f}",
            "general_rate": c["general_rate"],
            "chosen": c["code"] == chosen,
        }
        for c in floor.get("candidates", [])[:5]
    ]
    if not rows:
        return None
    return {
        "view": "candidate_table",
        "as_of": values["as_of"],
        "floor_unsure": bool(floor.get("abstain")),
        "rows": rows,
    }


def _precedents(values: dict[str, Any], decision: dict[str, Any]) -> dict[str, Any] | None:
    cited = set(decision.get("precedent_ids") or [])
    floor = values.get("floor") or {}
    seen = list(dict.fromkeys(i for c in floor.get("candidates", []) for i in c["precedent_ids"]))
    rulings = [{"id": i, "cited": i in cited} for i in [*sorted(cited - set(seen)), *seen][:10]]
    recall = values.get("recall")
    house = None
    if recall:
        p = recall["precedent"]
        house = {
            "code": dotted(p["code"]),
            "approved_by": p["approved_by"],
            "approved_at": p["approved_at"],
            "stale": bool(recall["stale"]),
        }
    if not rulings and house is None:
        return None
    return {"view": "precedent_list", "rulings": rulings, "house": house}


def _lines(
    values: dict[str, Any], decision: dict[str, Any], history: Callable[[str], list[dict[str, Any]]] | None
) -> list[dict[str, Any]]:
    by_id = {q["line_id"]: q for c in (values.get("floor") or {}).get("candidates", []) for q in c["lines"]}
    out: list[dict[str, Any]] = []
    for quote in decision.get("quotes") or []:
        line = by_id.get(quote["line_id"])
        if line is None:
            continue
        versions = []
        if history is not None and len(line["code"]) >= 8:
            versions = [
                {
                    "release": str(v["release"]),
                    "valid_from": str(v["valid_from"])[:10],
                    "valid_to": str(v["valid_to"])[:10] if v.get("valid_to") else None,
                    "general": str(v.get("general") or "")[:60],
                }
                for v in history(line["code"])[:20]
            ]
        out.append(
            {
                "view": "schedule_line",
                "line_id": line["line_id"],
                "code": dotted(line["code"]),
                "text": quote["text"],
                "release": line["release"],
                "history": versions,
            }
        )
    return out


def views_for(
    turn: Turn, values: dict[str, Any], history: Callable[[str], list[dict[str, Any]]] | None = None
) -> tuple[list[dict[str, Any]], list[str]]:
    """The views for one turn, from the turn and the graph state it paused or ended on."""
    case = turn.case_id
    raw: list[dict[str, Any]] = []
    if turn.paused and turn.pause is not None and turn.pause.get("kind") == "fact":
        fields = [f for f in turn.pause.get("facts_missing", []) if f in FACT_FIELDS] or ["what"]
        raw.append(
            {
                "view": "missing_fact_form",
                "case_id": case,
                "question": turn.pause["question"],
                "fields": fields,
            }
        )
        table = _candidates(values, None)
        return accept([*raw, *([table] if table else [])])
    if turn.paused and turn.pause is not None:
        decision = dict(turn.pause.get("decision") or {})
        status = "awaiting approval"
        approval = None
    else:
        record = turn.record or {}
        decision = dict(record.get("decision") or {})
        status = str(record.get("status"))
        approval = record.get("approval")
    if decision.get("outcome") != "decide":
        reason = str(decision.get("reason") or "no model and no floor answer")
        raw.append(
            {
                "view": "refusal_notice",
                "case_id": case,
                "reason": reason,
                "explanation": decision.get("explanation", ""),
            }
        )
        table = _candidates(values, None)
        return accept([*raw, *([table] if table else [])])
    raw.append(
        {
            "view": "classification_card",
            "case_id": case,
            "status": status,
            "code": dotted(decision["code"]),
            "rule": decision["rule"],
            "confidence": f"{float(decision['confidence']):.2f}",
            "reasoner": values.get("reasoner", "none"),
            "skill": values.get("skill"),
            "as_of": values["as_of"],
            "explanation": decision.get("explanation", ""),
            "approved_by": approval["approver"] if approval else None,
        }
    )
    if status == "awaiting approval" and turn.pause is not None:
        raw.append(
            {
                "view": "approval_request",
                "case_id": case,
                "code": dotted(decision["code"]),
                "reasons": list(turn.pause.get("reasons") or []),
                "evidence_hash": turn.pause.get("evidence_hash"),
                "role": APPROVER_ROLE,
            }
        )
    for part in (_candidates(values, decision["code"]), _precedents(values, decision)):
        if part:
            raw.append(part)
    raw.extend(_lines(values, decision, history))
    return accept(raw)
