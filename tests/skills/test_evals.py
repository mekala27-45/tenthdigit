"""The rule tier checks each case against the schedule and the skill, with no model."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError
from tenthdigit_skills import evals, ground
from tenthdigit_skills.model import Meta, Skill

SOURCES = ground.Sources(
    skill="tiny",
    release="R1",
    documents={},
    quotes=[],
    lines={"9403": "Other furniture", "9403.60.80": "Other", "7009.92.50": "Over 929 cm2"},
)


def skill(kind: str = "family") -> Skill:
    meta = Meta.model_validate({"kind": kind, "headings": ["9403"], "facts": ["material"]})
    return Skill(
        name="tiny",
        description="A tiny skill for the unit tests of the rule tier and nothing else.",
        meta=meta,
        body="",
        quotes=[],
        codes=[],
        path=Path("skills/tiny/SKILL.md"),
    )


def case(i: int, **target: str) -> dict[str, str]:
    expect = {"code": "decide", "fact": "ask", "reason": "refuse"}[next(iter(target))]
    return {
        "id": f"case-{i}",
        "product": "A product written for the test.",
        "expect": expect,
        "because": "Because the test says so.",
        **target,
    }


def good_cases() -> list[dict[str, str]]:
    cases = [case(i, code="9403.60.80") for i in range(8)]
    return [*cases, case(8, fact="material"), case(9, reason="not in this family")]


def test_ten_good_cases_pass() -> None:
    ev = evals.Eval.model_validate({"skill": "tiny", "synthetic": True, "cases": good_cases()})
    assert evals.rule_tier(skill(), ev, SOURCES) == evals.Tier(status="passed")


def test_a_case_names_exactly_its_one_target() -> None:
    bad = {**case(0, code="9403.60.80"), "fact": "material"}
    with pytest.raises(ValidationError, match="names a code and nothing else"):
        evals.Case.model_validate(bad)


def test_an_eval_must_say_it_is_synthetic() -> None:
    with pytest.raises(ValidationError):
        evals.Eval.model_validate({"skill": "tiny", "synthetic": False, "cases": good_cases()})


def test_the_rule_tier_names_each_problem() -> None:
    cases = good_cases()
    cases[0] = case(0, code="7009.92.50")
    cases[1] = case(1, code="9403.10.00")
    cases[8] = case(8, fact="color")
    cases[9] = case(9, reason="too hard")
    ev = evals.Eval.model_validate({"skill": "tiny", "synthetic": True, "cases": cases})
    tier = evals.rule_tier(skill(), ev, SOURCES)
    assert tier.status == "failed"
    assert "case-0: 7009.92.50 is outside the family's headings" in tier.problems
    assert "case-1: 9403.10.00 is not grounded" in tier.problems
    assert "case-8: 'color' is not one of the skill's deciding facts" in tier.problems
    assert "case-9: 'too hard' is not a reason the desk refuses for" in tier.problems


def test_a_family_needs_an_ask_and_ten_cases() -> None:
    cases = [case(i, code="9403.60.80") for i in range(9)]
    ev = evals.Eval.model_validate({"skill": "tiny", "synthetic": True, "cases": cases})
    tier = evals.rule_tier(skill(), ev, SOURCES)
    assert "9 cases, not 10" in tier.problems
    assert "a goods family eval has at least one decision and one ask" in tier.problems


def test_a_procedure_may_decide_outside_any_heading() -> None:
    cases = good_cases()
    cases[0] = case(0, code="7009.92.50")
    ev = evals.Eval.model_validate({"skill": "tiny", "synthetic": True, "cases": cases})
    assert evals.rule_tier(skill("procedure"), ev, SOURCES).status == "passed"


def test_a_skill_loads_unless_a_tier_failed() -> None:
    passed, failed, none = (evals.Tier(status=s) for s in ("passed", "failed", "not recorded"))
    ok = evals.Result(skill="tiny", cases=10, grounding=passed, rules=passed, behavior=none)
    assert ok.loads
    assert not ok.model_copy(update={"behavior": failed}).loads
    assert not ok.model_copy(update={"grounding": failed}).loads
