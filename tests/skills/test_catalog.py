"""The catalog lists every skill and loads only those whose eval passed."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from tenthdigit_skills.catalog import Catalog, load_skill_tool

ROOT = Path(__file__).resolve().parents[2]


def results(tmp_path: Path, failing: str | None) -> Path:
    report = json.loads((ROOT / "results" / "skills" / "evals.json").read_text(encoding="utf-8"))
    for entry in report["skills"]:
        if entry["skill"] == failing:
            entry["rules"] = {"status": "failed", "problems": ["planted for the test"]}
    path = tmp_path / "evals.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    return path


def test_every_committed_skill_is_listed_and_loads() -> None:
    catalog = Catalog(ROOT / "skills", ROOT / "results" / "skills" / "evals.json")
    names = [e.name for e in catalog.entries()]
    assert len(names) == 9
    assert catalog.loadable() == sorted(names)
    loaded = catalog.load("glassware")
    assert loaded.behavior == "not recorded"
    assert loaded.quotes == 4


def test_a_skill_whose_eval_failed_does_not_load(tmp_path: Path) -> None:
    catalog = Catalog(ROOT / "skills", results(tmp_path, failing="glassware"))
    assert "glassware" not in catalog.loadable()
    with pytest.raises(PermissionError, match="does not load"):
        catalog.load("glassware")


def test_a_skill_with_no_result_does_not_load(tmp_path: Path) -> None:
    shutil.copytree(ROOT / "skills" / "glassware", tmp_path / "skills" / "glassware")
    catalog = Catalog(tmp_path / "skills", tmp_path / "missing.json")
    assert catalog.loadable() == []


def test_the_tool_loads_by_name_and_refuses_the_rest(tmp_path: Path) -> None:
    from langchain_core.tools import StructuredTool

    tool = load_skill_tool(Catalog(ROOT / "skills", results(tmp_path, failing="glassware")))
    assert isinstance(tool, StructuredTool)
    assert tool.name == "load_skill"
    body = tool.invoke({"name": "lamps-and-lighting"})
    assert body["name"] == "lamps-and-lighting"
    assert "9405" in body["body"]
    assert "error" in tool.invoke({"name": "glassware"})
    assert "error" in tool.invoke({"name": "no-such-skill"})
