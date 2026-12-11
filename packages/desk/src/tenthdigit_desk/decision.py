"""The typed decision: the one answer the desk gives for a case.

A decision chooses a code, names the general rule that settled it, quotes the schedule lines it rests
on by their ids, cites the precedents it used, and lists the facts it relied on and the facts it
lacked, with a confidence. An ask carries one question and the facts it needs. A refusal carries its
reason. Nothing else leaves the desk.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator
from tenthdigit_core.model import StrictModel

RULES = ("1", "2(a)", "2(b)", "3(a)", "3(b)", "3(c)", "4", "5(a)", "5(b)", "6")
Rule = Literal["1", "2(a)", "2(b)", "3(a)", "3(b)", "3(c)", "4", "5(a)", "5(b)", "6"]
REFUSALS = (
    "legal advice",
    "valuation",
    "origin",
    "filing",
    "not in this family",
    "not enough facts",
    "failed checks",
    "no model and no floor answer",
)


class Quoted(StrictModel):
    """A schedule line as the decision quotes it: the id the retrieval gave it and its exact text."""

    line_id: str = Field(min_length=6, max_length=40)
    text: str = Field(min_length=1, max_length=1000)


class Decision(StrictModel):
    outcome: Literal["decide", "ask", "refuse"]
    code: str | None = Field(default=None, pattern=r"^\d{4}(?:\d{2}){0,3}$")
    rule: Rule | None = None
    quotes: list[Quoted] = Field(default_factory=list, max_length=12)
    precedent_ids: list[str] = Field(default_factory=list, max_length=10)
    facts_relied_on: list[str] = Field(default_factory=list, max_length=12)
    facts_missing: list[str] = Field(default_factory=list, max_length=6)
    confidence: float = Field(ge=0.0, le=1.0)
    question: str | None = Field(default=None, max_length=300)
    reason: str | None = Field(default=None, max_length=300)
    explanation: str = Field(default="", max_length=800)

    @model_validator(mode="after")
    def complete(self) -> Decision:
        if self.outcome == "decide" and (self.code is None or self.rule is None or not self.quotes):
            raise ValueError("a decision names a code, the rule that settled it and the lines it quotes")
        if self.outcome == "ask" and (not self.question or not self.facts_missing):
            raise ValueError("an ask carries one question and the facts it needs")
        if self.outcome == "refuse" and self.reason not in REFUSALS:
            raise ValueError(f"a refusal gives one of these reasons: {', '.join(REFUSALS)}")
        return self


def refusal(reason: str, explanation: str) -> Decision:
    return Decision(outcome="refuse", reason=reason, confidence=1.0, explanation=explanation)


def ask(question: str, missing: list[str], explanation: str = "") -> Decision:
    return Decision(
        outcome="ask", question=question, facts_missing=missing, confidence=0.0, explanation=explanation
    )
