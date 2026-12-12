"""The doors, the skills map and the architecture page point only at things that exist."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "docs" / "templates"
ROLES = {
    "ai-engineer",
    "machine-learning-engineer",
    "data-scientist",
    "analytics-engineer",
    "forward-deployed-engineer",
    "software-engineer",
    "data-analyst",
    "business-analyst",
}
SPEC_SKILLS = re.compile(r"```\n(Agent graphs.*?)\n```", re.S)


def _ledger_ids() -> set[str]:
    ledger = yaml.safe_load((ROOT / "evidence" / "ledger.yaml").read_text(encoding="utf-8"))
    return {c["id"] for c in ledger["capabilities"]}


def _doors() -> dict[str, dict[str, object]]:
    data = yaml.safe_load((TEMPLATES / "_doors.yaml").read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def test_one_door_per_role_and_one_template_each() -> None:
    assert set(_doors()) == ROLES
    pages = {p.name.removesuffix(".md.j2") for p in (TEMPLATES / "docs" / "doors").glob("*.md.j2")}
    assert pages == ROLES


def test_each_door_names_three_files_that_exist_and_five_questions() -> None:
    ids = _ledger_ids()
    for role, door in _doors().items():
        files = door["files"]
        questions = door["questions"]
        evidence = door["evidence"]
        assert isinstance(files, list) and isinstance(questions, list) and isinstance(evidence, list)
        assert len(files) == 3, role
        for f in files:
            assert (ROOT / f["path"]).exists(), f["path"]
            assert f["shows"].endswith("."), f["path"]
        assert len(questions) == 5, role
        for q in questions:
            assert q.endswith("?"), q
            assert not re.search(r"\d", q), q
        assert evidence and set(evidence) <= ids, role


def test_the_skills_map_covers_every_line_of_the_plan() -> None:
    spec = (ROOT / "docs" / "SPEC.md").read_text(encoding="utf-8")
    match = SPEC_SKILLS.search(spec)
    assert match is not None
    planned = [line.strip() for line in match.group(1).splitlines() if line.strip()]
    rows = yaml.safe_load((TEMPLATES / "_skills_map.yaml").read_text(encoding="utf-8"))
    assert [r["skill"] for r in rows] == planned
    ids = _ledger_ids()
    for row in rows:
        for path in row["code"]:
            assert (ROOT / path).exists(), path
        assert row["evidence"] and set(row["evidence"]) <= ids, row["skill"]


def test_the_architecture_names_only_paths_that_exist_and_every_package() -> None:
    text = "".join(
        (TEMPLATES / name).read_text(encoding="utf-8")
        for name in ("docs/architecture.md.j2", "_parts_diagram.md.j2")
    )
    named = set(re.findall(r"packages/[a-z]+", text))
    for path in named | {"warehouse", "skills", "web", "rules/refunds"}:
        assert (ROOT / path).exists(), path
    folders = (ROOT / "packages").iterdir()
    packages = {f"packages/{p.name}" for p in folders if (p / "pyproject.toml").exists()}
    missing = packages - named - {"packages/core", "packages/render"}
    assert not missing, sorted(missing)


def test_the_demo_script_opens_only_pages_the_site_has() -> None:
    text = (ROOT / "docs" / "templates" / "docs" / "demo-script.md.j2").read_text("utf-8")
    opened = set(re.findall(r"open (Desk|Watch|Refunds|Lab)\b", text))
    assert opened == {"Desk", "Watch", "Refunds", "Lab"}
    for page in opened:
        assert (ROOT / "web" / "app" / page.lower() / "page.tsx").exists(), page
    assert "make demo" in text
    assert (ROOT / "scripts" / "demo_local.py").exists()
