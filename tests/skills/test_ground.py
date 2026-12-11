"""Grounding finds every quote in its source and every code in the release, or says what is wrong."""

from __future__ import annotations

from pathlib import Path

import pytest
from tenthdigit_skills import ground, parse
from tenthdigit_skills.model import Skill

ROWS = [
    {"htsno": "9403", "description": "Other furniture and parts thereof:"},
    {"htsno": "9403.60", "description": "Other wooden furniture:"},
    {"htsno": "9403.60.80", "description": "Other"},
    {"htsno": "9403.10.00.00", "description": "Metal furniture of a kind used in offices"},
]
TEXTS = {"Chapter 94": "Notes 1. This chapter does not cover: (b) Mirrors of heading 7009; 2. Articles."}
DIGESTS = {"Chapter 94": "abc"}

SKILL = """---
name: tiny-family
description: Classify a tiny test family of furniture for the unit tests of grounding only.
metadata:
  kind: family
  headings: ["9403"]
  facts: ["material"]
---

Office pieces go to 9403.10.00.

From Chapter 94, note 1(b):

> (b) Mirrors of heading 7009;

From line 9403:

> Other furniture and parts thereof:
"""


def skill_from(tmp_path: Path, text: str = SKILL) -> Skill:
    folder = tmp_path / "tiny-family"
    folder.mkdir()
    (folder / "SKILL.md").write_text(text, encoding="utf-8")
    return parse.read(folder / "SKILL.md")


def test_a_grounded_skill_builds_its_sources(tmp_path: Path) -> None:
    built = ground.build(skill_from(tmp_path), TEXTS, DIGESTS, ground.Schedule(ROWS), "R1", ["9403.60.80"])
    assert built.documents == {"Chapter 94": "abc"}
    assert built.quotes[0].at == TEXTS["Chapter 94"].index("(b) Mirrors of heading 7009;")
    assert set(built.lines) == {"9403", "9403.10.00", "9403.60.80"}
    assert built.lines["9403.10.00"] == "Metal furniture of a kind used in offices"


def test_a_quote_not_in_the_note_fails(tmp_path: Path) -> None:
    skill = skill_from(tmp_path, SKILL.replace("Mirrors of heading 7009", "Mirrors of heading 7010"))
    problems = ground.problems_with(skill, TEXTS, ground.Schedule(ROWS))
    assert any("not in the document" in p for p in problems)


def test_a_line_quoted_wrong_fails(tmp_path: Path) -> None:
    skill = skill_from(tmp_path, SKILL.replace("> Other furniture and parts thereof:", "> Furniture:"))
    assert any("the line reads" in p for p in ground.problems_with(skill, TEXTS, ground.Schedule(ROWS)))


def test_an_unknown_code_fails(tmp_path: Path) -> None:
    skill = skill_from(tmp_path, SKILL.replace("9403.10.00", "9403.11.00"))
    assert ground.problems_with(skill, TEXTS, ground.Schedule(ROWS)) == [
        "9403.11.00: no such line in the release"
    ]


def test_an_eval_code_outside_the_release_stops_the_build(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="eval case names a line"):
        ground.build(skill_from(tmp_path), TEXTS, DIGESTS, ground.Schedule(ROWS), "R1", ["9403.99.99"])


def test_agrees_catches_an_edit_made_after_grounding(tmp_path: Path) -> None:
    built = ground.build(skill_from(tmp_path), TEXTS, DIGESTS, ground.Schedule(ROWS), "R1", [])
    edited = tmp_path / "edited"
    edited.mkdir()
    changed = SKILL.replace("Mirrors of heading 7009;", "Mirrors;").replace("tiny-family", "edited")
    (edited / "SKILL.md").write_text(changed, encoding="utf-8")
    problems = ground.agrees(parse.read(edited / "SKILL.md"), built)
    assert problems == ["Chapter 94, note 1(b): not in sources.json; rebuild the skill sources"]


def test_sources_round_trip_through_the_file(tmp_path: Path) -> None:
    built = ground.build(skill_from(tmp_path), TEXTS, DIGESTS, ground.Schedule(ROWS), "R1", [])
    ground.write(built, tmp_path / "sources.json")
    assert ground.read(tmp_path / "sources.json") == built
