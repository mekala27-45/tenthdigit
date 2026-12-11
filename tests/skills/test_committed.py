"""Every committed skill agrees with the sources CI grounded it in, and its eval result is current."""

from __future__ import annotations

from pathlib import Path

import pytest
from tenthdigit_skills import evals, ground, parse
from tenthdigit_skills.model import Skill

from scripts import eval_skills

ROOT = Path(__file__).resolve().parents[2]
SKILLS = parse.read_all(ROOT / "skills")


@pytest.mark.parametrize("skill", SKILLS, ids=[s.name for s in SKILLS])
def test_the_skill_agrees_with_its_sources(skill: Skill) -> None:
    sources = ground.read(skill.path.parent / "sources.json")
    assert sources.skill == skill.name
    assert ground.agrees(skill, sources) == []


@pytest.mark.parametrize("skill", SKILLS, ids=[s.name for s in SKILLS])
def test_the_skill_has_ten_synthetic_cases(skill: Skill) -> None:
    ev = evals.read(ROOT / "evals" / "skills" / f"{skill.name}.yaml")
    assert ev.synthetic is True
    assert len(ev.cases) == evals.CASES_PER_SKILL


def test_six_families_and_three_procedures() -> None:
    kinds = sorted(s.meta.kind for s in SKILLS)
    assert kinds == ["family"] * 6 + ["procedure"] * 3


def test_the_eval_results_are_current() -> None:
    written = (ROOT / "results" / "skills" / "evals.json").read_text(encoding="utf-8")
    assert eval_skills.render(eval_skills.results()) == written
