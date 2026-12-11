"""A SKILL.md is read into frontmatter, quotes and the codes it names as its own."""

from __future__ import annotations

from pathlib import Path

import pytest
from tenthdigit_skills import parse

FRONT = """---
name: {name}
description: Classify a test family of goods for the unit tests of the skill parser only.
metadata:
  kind: family
  headings: ["9403"]
  facts: ["material"]
---
"""


def write(tmp_path: Path, body: str, name: str = "test-family") -> Path:
    folder = tmp_path / name
    folder.mkdir()
    path = folder / "SKILL.md"
    path.write_text(FRONT.format(name=name) + body, encoding="utf-8")
    return path


def test_a_quote_keeps_its_source_and_folds_its_text(tmp_path: Path) -> None:
    body = "Intro naming 9403.60.80.\n\nFrom Chapter 94, note 2:\n\n> 2. Articles\n> of 9401.10 here.\n"
    skill = parse.read(write(tmp_path, body))
    assert [(q.source, q.document, q.text) for q in skill.quotes] == [
        ("Chapter 94, note 2", "Chapter 94", "2. Articles of 9401.10 here.")
    ]
    assert skill.codes == ["9403.60.80"]


def test_a_line_quote_names_its_code(tmp_path: Path) -> None:
    skill = parse.read(write(tmp_path, "From line 9403:\n\n> Other furniture and parts thereof:\n"))
    assert skill.quotes[0].code == "9403"
    assert skill.quotes[0].document is None


def test_heading_mentions_count_as_codes(tmp_path: Path) -> None:
    skill = parse.read(write(tmp_path, "Mirrors go to heading 7009, and lamps to headings 9405.\n"))
    assert skill.codes == ["7009", "9405"]


def test_a_quote_with_no_source_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no source line"):
        parse.read(write(tmp_path, "Some text.\n\n> a stray quote\n"))


def test_a_source_the_fetch_does_not_hold_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not a source"):
        parse.read(write(tmp_path, "From Chapter 12, note 1:\n\n> 1. Seeds.\n"))


def test_the_name_must_be_the_folder_name(tmp_path: Path) -> None:
    path = write(tmp_path, "Body.\n")
    renamed = path.parent.with_name("another-name")
    path.parent.rename(renamed)
    with pytest.raises(ValueError, match="folder name"):
        parse.read(renamed / "SKILL.md")
