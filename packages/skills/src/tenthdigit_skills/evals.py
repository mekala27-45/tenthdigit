"""The eval of a skill: ten cases, each with the behavior the schedule calls for.

Truth is written by rule from the schedule text, never by a model, and every case is synthetic: a
product description written for the eval, not taken from a ruling. There are two tiers.

The rule tier runs on every commit with no model. It checks that each case is well formed and
agrees with the skill: a decision names a line that exists, inside the skill's headings when the
skill is a goods family; an ask names a fact the skill lists as deciding; a refusal names one of the
reasons the desk refuses for.

The behavior tier runs the desk with the skill loaded and grades what it did against each case. It
runs from recordings; until a provider key exists there are none, and the tier says so.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import Field, model_validator
from tenthdigit_core.model import StrictModel

from tenthdigit_skills.ground import Sources
from tenthdigit_skills.model import Skill

REFUSALS = ("legal advice", "valuation", "origin", "not in this family")
CASES_PER_SKILL = 10


class Case(StrictModel):
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{2,60}$")
    product: str = Field(min_length=10, max_length=600)
    expect: Literal["decide", "ask", "refuse"]
    code: str | None = None
    fact: str | None = None
    reason: str | None = None
    because: str = Field(min_length=10, max_length=400)

    @model_validator(mode="after")
    def one_target(self) -> Case:
        wanted = {"decide": "code", "ask": "fact", "refuse": "reason"}[self.expect]
        given = {k for k in ("code", "fact", "reason") if getattr(self, k) is not None}
        if given != {wanted}:
            raise ValueError(
                f"{self.id}: a case that expects {self.expect} names a {wanted} and nothing else"
            )
        return self


class Eval(StrictModel):
    skill: str
    synthetic: Literal[True]
    cases: list[Case]


class Tier(StrictModel):
    status: Literal["passed", "failed", "not recorded"]
    problems: list[str] = Field(default_factory=list)


class Result(StrictModel):
    skill: str
    cases: int
    grounding: Tier
    rules: Tier
    behavior: Tier

    @property
    def loads(self) -> bool:
        return (
            self.grounding.status == "passed"
            and self.rules.status == "passed"
            and self.behavior.status != "failed"
        )


def read(path: Path) -> Eval:
    return Eval.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def codes_of(ev: Eval) -> list[str]:
    return sorted({c.code for c in ev.cases if c.code})


def rule_tier(skill: Skill, ev: Eval, sources: Sources) -> Tier:
    problems: list[str] = []
    if ev.skill != skill.name:
        problems.append(f"the eval is for {ev.skill!r}")
    if len(ev.cases) != CASES_PER_SKILL:
        problems.append(f"{len(ev.cases)} cases, not {CASES_PER_SKILL}")
    ids = [c.id for c in ev.cases]
    if len(set(ids)) != len(ids):
        problems.append("two cases share an id")
    kinds = {c.expect for c in ev.cases}
    if skill.meta.kind == "family" and not {"decide", "ask"} <= kinds:
        problems.append("a goods family eval has at least one decision and one ask")
    for case in ev.cases:
        if case.code is not None:
            if case.code not in sources.lines:
                problems.append(f"{case.id}: {case.code} is not grounded")
            if skill.meta.kind == "family" and case.code[:4] not in skill.meta.headings:
                problems.append(f"{case.id}: {case.code} is outside the family's headings")
        if case.fact is not None and skill.meta.facts and case.fact not in skill.meta.facts:
            problems.append(f"{case.id}: {case.fact!r} is not one of the skill's deciding facts")
        if case.reason is not None and case.reason not in REFUSALS:
            problems.append(f"{case.id}: {case.reason!r} is not a reason the desk refuses for")
    return Tier(status="failed" if problems else "passed", problems=problems)
