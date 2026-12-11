"""The desk as a LangGraph graph, with pauses that survive a restart.

intake    screen what the importer asks; refuse legal advice, valuation, origin and filing
retrieve  the floor's candidates in force on the as of date, and any house precedent
clarify   pause with one question when a deciding fact is missing, such as a material that would
          change the chapter; resume with the answer
skill     load the skill for the goods family of the first candidate; refuse goods outside the families
reason    one typed decision, from the first reasoner that can answer
verify    the code checks; a failed decision goes back once, then is refused
decide    accept, or pause for a person when confidence is low, the duty gap between the top two
          candidates is wide, or the house precedent disagrees
record    the decision with the version of every source it used

Approval is application code: the resume value names who approved, and the record keeps when, the
decision and a hash of the evidence shown. A model never approves.
"""

from __future__ import annotations

import json
import math
import operator
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Any, Literal, TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from pydantic import Field
from tenthdigit_core.hashing import sha256_text
from tenthdigit_core.model import StrictModel
from tenthdigit_models.floor import Candidate, Floor, FloorAnswer, ProductFacts
from tenthdigit_providers.prices import PriceBook
from tenthdigit_skills.catalog import Catalog
from tenthdigit_tracing import agent_span, carrier, fail, reason_span, tool_span, verify_span

from tenthdigit_desk.decision import Decision, refusal
from tenthdigit_desk.memory import HousePrecedent, Memory, Recall, key_of
from tenthdigit_desk.reasoners import FloorReasoner, Packet, Reasoner, Unavailable, spent
from tenthdigit_desk.safety import screen
from tenthdigit_desk.verify import Evidence, verify

FACT_FIELDS = ("what", "material", "use", "composition", "form")
_PERCENT = re.compile(r"^\s*(\d+(?:\.\d+)?)%\s*$")


class DeskConfig(StrictModel):
    confidence_threshold: float = Field(ge=0.0, le=1.0)
    duty_gap_points: float = Field(ge=0.0)
    max_rounds: int = Field(ge=0, le=5)
    max_attempts: int = Field(ge=1, le=3)
    set_on: str
    reason: str

    @classmethod
    def load(cls, path: Path) -> DeskConfig:
        return cls.model_validate_json(path.read_text(encoding="utf-8"))


class Approval(StrictModel):
    """What the application passes on resume when a person has looked at a paused decision."""

    approver: str = Field(pattern=r"^[A-Za-z][A-Za-z .'-]{1,60}$")
    approved: bool
    note: str = Field(default="", max_length=300)


class State(TypedDict, total=False):
    case_id: str
    as_of: str
    facts: dict[str, str]
    request: str
    floor: dict[str, Any]
    recall: dict[str, Any] | None
    ask: dict[str, Any] | None
    skill: str | None
    decision: dict[str, Any]
    problems: list[str]
    attempts: int
    rounds: int
    reasoner: str
    approval: dict[str, Any] | None
    status: str
    record: dict[str, Any]
    trace: dict[str, str]
    spent: Annotated[list[dict[str, Any]], operator.add]
    events: Annotated[list[str], operator.add]


def ad_valorem(rate: str) -> float | None:
    if rate.strip().lower() == "free":
        return 0.0
    match = _PERCENT.match(rate)
    return float(match.group(1)) if match else None


def tokens(text: str) -> int:
    return math.ceil(len(text) / 4)


@dataclass
class Desk:
    floor: Floor
    catalog: Catalog
    config: DeskConfig
    reasoners: Sequence[Reasoner] = field(default_factory=lambda: [FloorReasoner()])
    memory: Memory = field(default_factory=Memory)
    clock: Callable[[], datetime] = field(default=lambda: datetime.now(UTC))
    prices: PriceBook = field(default_factory=PriceBook.load)

    # The nodes. Each returns a Command naming the next node, so the flow reads top to bottom.

    def intake(self, state: State) -> Command[Literal["retrieve", "record"]]:
        ProductFacts.model_validate(state["facts"])
        refused = screen(state.get("request", ""))
        if refused is not None:
            reason, line = refused
            return Command(
                update={
                    "decision": refusal(reason, line).model_dump(),
                    "events": [f"intake: refused, {reason}"],
                },
                goto="record",
            )
        return Command(update={"events": ["intake: facts read"]}, goto="retrieve")

    def retrieve(self, state: State) -> Command[Literal["clarify", "skill", "record"]]:
        as_of = date.fromisoformat(state["as_of"])
        round_ = state.get("rounds", 0)
        with tool_span("floor_classify", f"{state['case_id']}-classify-{round_}") as span:
            answer = self.floor.classify(ProductFacts.model_validate(state["facts"]), as_of)
            span.set_attribute("tenthdigit.candidates", len(answer.candidates))
            span.set_attribute("tenthdigit.floor.abstain", bool(answer.abstain))
        with tool_span("recall_house_precedent", f"{state['case_id']}-recall-{round_}") as span:
            recall = self.memory.recall(state["facts"], as_of, self.floor.store.is_valid)
            span.set_attribute(
                "tenthdigit.recall", "none" if recall is None else "stale" if recall.stale else "found"
            )
        update: dict[str, Any] = {
            "floor": json.loads(answer.model_dump_json()),
            "recall": json.loads(recall.model_dump_json()) if recall else None,
            "ask": None,
            "events": [f"retrieve: {len(answer.candidates)} candidates"],
        }
        if recall is not None and recall.stale:
            update["events"] = [*update["events"], "retrieve: the house precedent is stale and is not used"]
        missing = [f for f in ("material", "use") if not state["facts"].get(f)]
        if not answer.candidates or (answer.abstain and missing):
            return Command(update=update, goto="clarify")
        if answer.abstain:
            update["events"] = [
                *update["events"],
                "retrieve: the floor is unsure, and the deciding facts are given, so a person reviews",
            ]
            return Command(update=update, goto="skill")
        chapters = sorted({c.code[:2] for c in answer.candidates[:3]})
        if not state["facts"].get("material") and len(chapters) > 1:
            update["ask"] = {
                "question": "What is the product made of? The closest lines sit under different materials.",
                "facts_missing": ["material"],
            }
            event = "retrieve: the material is missing and decides the heading"
            update["events"] = [*update["events"], event]
            return Command(update=update, goto="clarify")
        return Command(update=update, goto="skill")

    def clarify(self, state: State) -> Command[Literal["retrieve", "record"]]:
        rounds = state.get("rounds", 0)
        asked = state.get("decision") or {}
        pending = state.get("ask") or {}
        if asked.get("outcome") == "ask":
            question, missing = str(asked["question"]), list(asked["facts_missing"])
        elif pending:
            question, missing = str(pending["question"]), list(pending["facts_missing"])
        else:
            question = str(state["floor"].get("reason") or "Which fact decides this product?")
            missing = [f for f in ("material", "use") if not state["facts"].get(f)] or ["what"]
        if rounds >= self.config.max_rounds:
            line = "The facts given do not settle a line, and the questions allowed for this case are used."
            return Command(
                update={
                    "decision": refusal("not enough facts", line).model_dump(),
                    "events": ["clarify: out of rounds"],
                },
                goto="record",
            )
        answer = interrupt({"kind": "fact", "question": question, "facts_missing": missing})
        facts = dict(state["facts"])
        given = unwrap(answer)
        for name in FACT_FIELDS:
            value = str(given.get(name, "")).strip()[:200]
            if value:
                facts[name] = f"{facts[name]}; {value}" if facts.get(name) else value
        return Command(
            update={
                "facts": facts,
                "rounds": rounds + 1,
                "attempts": 0,
                "problems": [],
                "decision": {},
                "ask": None,
                "events": ["clarify: resumed with an answer"],
            },
            goto="retrieve",
        )

    def skill(self, state: State) -> Command[Literal["reason", "record"]]:
        candidates = state["floor"]["candidates"]
        heading = candidates[0]["code"][:4] if candidates else ""
        families = [
            entry.name
            for entry in self.catalog.entries()
            if self.catalog.skills[entry.name].meta.kind == "family"
            and heading in self.catalog.skills[entry.name].meta.headings
        ]
        if not families:
            line = (
                f"The first candidate falls under heading {heading}, outside the goods families this desk "
                "covers, so it does not decide it."
            )
            return Command(
                update={
                    "skill": None,
                    "decision": refusal("not in this family", line).model_dump(),
                    "events": [f"skill: heading {heading} is outside the families"],
                },
                goto="record",
            )
        with tool_span("load_skill", f"{state['case_id']}-skill") as span:
            loadable = [name for name in families if name in self.catalog.loadable()]
            chosen = loadable[-1] if loadable else None
            span.set_attribute("tenthdigit.skill", chosen or "none")
        note = f"skill: loaded {chosen}" if chosen else f"skill: {families[-1]} does not load"
        return Command(update={"skill": chosen, "events": [note]}, goto="reason")

    def reason(self, state: State) -> Command[Literal["verify", "clarify", "record"]]:
        floor = FloorAnswer.model_validate(state["floor"])
        recall = Recall.model_validate(state["recall"]) if state.get("recall") else None
        skill = state.get("skill")
        packet = Packet(
            facts=ProductFacts.model_validate(state["facts"]),
            as_of=date.fromisoformat(state["as_of"]),
            candidates=floor.candidates,
            skill=skill,
            skill_body=self.catalog.load(skill).body if skill else "",
            problems=state.get("problems", []),
            house_code=recall.precedent.code if recall and not recall.stale else None,
        )
        events: list[str] = []
        used: list[dict[str, Any]] = []
        for reasoner in self.reasoners:
            with reason_span(reasoner.name) as span:
                try:
                    decision = reasoner(packet)
                except Unavailable as err:
                    fail(span, "unavailable")
                    decision = None
                    events.append(f"reason: {reasoner.name} unavailable, {err}")
                finally:
                    turn = spent(reasoner)
                    if turn is not None:
                        used.append(turn.model_dump())
                if decision is None:
                    continue
                span.set_attribute("tenthdigit.outcome", decision.outcome)
            events.append(f"reason: {reasoner.name} answered {decision.outcome}")
            update = {
                "decision": decision.model_dump(),
                "reasoner": reasoner.name,
                "attempts": state.get("attempts", 0) + 1,
                "spent": used,
                "events": events,
            }
            return Command(update=update, goto="clarify" if decision.outcome == "ask" else "verify")
        line = "No model could answer and the floor had no candidate, so the desk abstains."
        return Command(
            update={
                "decision": refusal("no model and no floor answer", line).model_dump(),
                "spent": used,
                "events": events,
            },
            goto="record",
        )

    def evidence(self, state: State) -> Evidence:
        floor = FloorAnswer.model_validate(state["floor"])
        found = Evidence()
        for c in floor.candidates:
            found.add_lines((q.line_id, q.text) for q in c.lines)
            found.precedent_ids.extend(c.precedent_ids)
            found.texts.append(f"{c.code} {c.display} {c.general_rate} {c.score}")
        found.texts.extend(v for v in state["facts"].values() if v)
        found.texts.append(state.get("request", ""))
        skill = state.get("skill")
        if skill:
            found.texts.append(self.catalog.load(skill).body)
        if state.get("recall"):
            found.texts.append(json.dumps(state["recall"]))
        return found

    def verify(self, state: State) -> Command[Literal["reason", "decide", "record"]]:
        decision = Decision.model_validate(state["decision"])
        with verify_span() as span:
            problems = verify(
                decision, self.evidence(state), date.fromisoformat(state["as_of"]), self.floor.store.is_valid
            )
            span.set_attribute("tenthdigit.verify.verdict", "fail" if problems else "pass")
            span.set_attribute("tenthdigit.verify.problems", len(problems))
        if not problems:
            return Command(update={"problems": [], "events": ["verify: passed"]}, goto="decide")
        events = [f"verify: {p}" for p in problems]
        if state.get("attempts", 0) < self.config.max_attempts:
            return Command(update={"problems": problems, "events": events}, goto="reason")
        line = ("The decision failed its checks on every attempt: " + "; ".join(problems))[:800]
        return Command(
            update={
                "problems": problems,
                "decision": refusal("failed checks", line).model_dump(),
                "events": events,
            },
            goto="record",
        )

    def approval_reasons(self, state: State, decision: Decision) -> list[str]:
        reasons: list[str] = []
        if decision.confidence < self.config.confidence_threshold:
            reasons.append("the confidence is under the threshold")
        candidates = [Candidate.model_validate(c) for c in state["floor"]["candidates"]]
        if len(candidates) > 1:
            first, second = ad_valorem(candidates[0].general_rate), ad_valorem(candidates[1].general_rate)
            if first is not None and second is not None and abs(first - second) > self.config.duty_gap_points:
                reasons.append("the duty gap between the top two candidates is wide")
        if state["floor"].get("abstain"):
            reasons.append("the floor was unsure of its first candidate")
        recall = state.get("recall")
        if recall and not recall["stale"] and recall["precedent"]["code"] != decision.code:
            reasons.append("the house precedent names another code")
        return reasons

    def decide(self, state: State) -> Command[Literal["record"]]:
        decision = Decision.model_validate(state["decision"])
        if decision.outcome == "refuse":
            return Command(update={"status": "refused", "events": ["decide: refused"]}, goto="record")
        reasons = self.approval_reasons(state, decision)
        if not reasons:
            return Command(update={"status": "accepted", "events": ["decide: accepted"]}, goto="record")
        shown = {"decision": state["decision"], "floor": state["floor"], "skill": state.get("skill")}
        digest = sha256_text(json.dumps(shown, sort_keys=True))
        answer = interrupt(
            {"kind": "approval", "reasons": reasons, "decision": state["decision"], "evidence_hash": digest}
        )
        approval = Approval.model_validate(unwrap(answer))
        record = {
            **approval.model_dump(),
            "at": self.clock().isoformat(timespec="seconds"),
            "evidence_hash": digest,
            "reasons": reasons,
        }
        status = "accepted" if approval.approved else "declined"
        return Command(
            update={
                "approval": record,
                "status": status,
                "events": [f"decide: {status} by {approval.approver}"],
            },
            goto="record",
        )

    def context(self, state: State) -> dict[str, Any]:
        skill = state.get("skill")
        notes = 0
        body = 0
        if skill:
            loaded = self.catalog.skills[skill]
            notes = sum(tokens(q.text) for q in loaded.quotes if q.document is not None)
            body = tokens(loaded.body) - notes
        lines = sum(
            tokens(q["text"]) for c in (state.get("floor") or {}).get("candidates", []) for q in c["lines"]
        )
        return {
            "method": "characters divided by 4, rounded up",
            "skills": body,
            "schedule_lines": lines,
            "notes": notes,
            "precedents": 0,
            "memory": tokens(json.dumps(state["recall"])) if state.get("recall") else 0,
        }

    def cost(self, used: list[dict[str, Any]]) -> dict[str, Any]:
        """Tokens per decision and their shadow price on the day of the run. A call answered from a
        recording reports the tokens of the call that was recorded."""
        on = self.clock().date()
        calls = sum(int(u["calls"]) for u in used)
        tin = sum(int(u["input_tokens"]) for u in used)
        tout = sum(int(u["output_tokens"]) for u in used)
        missing = sorted(
            {
                f"{u['provider']} {u['model']}"
                for u in used
                if int(u["calls"]) and self.prices.price(u["provider"], u["model"], on) is None
            }
        )
        total = Decimal(0)
        for u in used:
            if int(u["calls"]):
                price = self.prices.cost(
                    u["provider"], u["model"], int(u["input_tokens"]), int(u["output_tokens"]), on
                )
                total += price or Decimal(0)
        if not calls:
            note = "no model was called; the floor answers on this machine and uses no model tokens"
        elif missing:
            note = "the price book has no price for " + ", ".join(missing) + " on this day"
        else:
            note = (
                "shadow price at the paid list price in providers/prices.yaml; the free tier charged nothing"
            )
        return {
            "model_calls": calls,
            "replayed_calls": sum(int(u["replayed"]) for u in used),
            "input_tokens": tin,
            "output_tokens": tout,
            "shadow_usd": None if missing else f"{total:.8f}",
            "priced_on": on.isoformat(),
            "note": note,
        }

    def record(self, state: State) -> dict[str, Any]:
        decision = Decision.model_validate(state["decision"])
        status = state.get("status") or ("refused" if decision.outcome == "refuse" else "accepted")
        floor = state.get("floor") or {}
        releases = sorted({q["release"] for c in floor.get("candidates", []) for q in c["lines"]})
        skill = state.get("skill")
        record = {
            "case_id": state["case_id"],
            "as_of": state["as_of"],
            "status": status,
            "decision": decision.model_dump(),
            "reasoner": state.get("reasoner", "none"),
            "approval": state.get("approval"),
            "sources": {
                "schedule_releases": releases,
                "skill": skill,
                "skill_sha256": sha256_text(self.catalog.skills[skill].body) if skill else None,
                "floor_threshold": self.floor.config.threshold,
                "floor_margin": self.floor.config.margin,
                "precedent_index": floor.get("precedent_index", "not loaded"),
                "desk_config": self.config.set_on,
            },
            "claims_check": "not run: no model is set for it",
            "context": self.context(state),
            "cost": self.cost(state.get("spent", [])),
        }
        approval = state.get("approval")
        if status == "accepted" and approval and decision.code:
            self.memory.remember(
                HousePrecedent(
                    key=key_of(state["facts"]),
                    code=decision.code,
                    approved_by=approval["approver"],
                    approved_at=approval["at"],
                    case_id=state["case_id"],
                    as_of=date.fromisoformat(state["as_of"]),
                )
            )
        return {"status": status, "record": record, "events": [f"record: {status}"]}

    def graph(self, checkpointer: BaseCheckpointSaver[Any] | None) -> Any:
        g = StateGraph(State)
        for name in ("intake", "retrieve", "clarify", "skill", "reason", "verify", "decide", "record"):
            g.add_node(name, getattr(self, name))
        g.add_edge(START, "intake")
        g.add_edge("record", END)
        return g.compile(checkpointer=checkpointer)


class Turn(StrictModel):
    """What one call to the desk returns: a pause with its question, or the finished record."""

    case_id: str
    paused: bool
    pause: dict[str, Any] | None = None
    record: dict[str, Any] | None = None
    events: list[str]


def _turn(case_id: str, out: dict[str, Any]) -> Turn:
    pauses = out.get("__interrupt__") or []
    if pauses:
        return Turn(case_id=case_id, paused=True, pause=dict(pauses[0].value), events=out.get("events", []))
    return Turn(case_id=case_id, paused=False, record=out.get("record"), events=out.get("events", []))


def start(graph: Any, case_id: str, facts: ProductFacts, as_of: date, request: str = "") -> Turn:
    state: State = {
        "case_id": case_id,
        "as_of": as_of.isoformat(),
        "facts": facts.model_dump(),
        "request": request[:600],
        "attempts": 0,
        "rounds": 0,
        "spent": [],
        "events": [],
    }
    with agent_span(case_id) as span:
        state["trace"] = carrier()
        turn = _turn(case_id, graph.invoke(state, {"configurable": {"thread_id": case_id}}))
        mark(span, turn)
    return turn


def resume(graph: Any, case_id: str, value: dict[str, Any]) -> Turn:
    """Resume a paused case. The value is wrapped, because LangGraph does not deliver an empty
    resume value, and an empty answer to a question is still an answer."""
    wrapped = {"value": value}
    config = {"configurable": {"thread_id": case_id}}
    parent = graph.get_state(config).values.get("trace") or None
    with agent_span(case_id, parent=parent) as span:
        turn = _turn(case_id, graph.invoke(Command(resume=wrapped), config))
        mark(span, turn)
    return turn


def mark(span: Any, turn: Turn) -> None:
    """What the agent span says about the turn: paused and for what, or the status it ended on."""
    if turn.paused and turn.pause is not None:
        span.set_attribute("tenthdigit.paused", str(turn.pause.get("kind")))
    elif turn.record is not None:
        span.set_attribute("tenthdigit.status", str(turn.record.get("status")))


def unwrap(answer: Any) -> dict[str, Any]:
    if isinstance(answer, dict) and isinstance(answer.get("value"), dict):
        inner: dict[str, Any] = answer["value"]
        return inner
    return {}
