"""The skill catalog and the load skill tool.

The catalog gives the desk every skill's name and description. The tool brings in one body on
demand. A skill loads only when its eval result says it is grounded, its cases agree with it under
the rule tier, and the behavior tier has not failed. A behavior tier that has no recordings yet does
not block a load, and the tool says so in what it returns, so a decision made with that skill can
say the same.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import Field
from tenthdigit_core.model import StrictModel

from tenthdigit_skills import parse
from tenthdigit_skills.evals import Result
from tenthdigit_skills.model import Skill


class Entry(StrictModel):
    name: str
    description: str
    kind: str


class Loaded(StrictModel):
    name: str
    body: str
    quotes: int
    characters: int
    behavior: str


class Catalog:
    def __init__(self, skills_dir: Path, results_path: Path) -> None:
        self.skills = {s.name: s for s in parse.read_all(skills_dir)}
        raw = json.loads(results_path.read_text(encoding="utf-8")) if results_path.exists() else {}
        self.results = {r["skill"]: Result.model_validate(r) for r in raw.get("skills", [])}

    def entries(self) -> list[Entry]:
        return [Entry(name=s.name, description=s.description, kind=s.meta.kind) for s in self.skills.values()]

    def loadable(self) -> list[str]:
        return sorted(n for n in self.skills if n in self.results and self.results[n].loads)

    def load(self, name: str) -> Loaded:
        skill: Skill | None = self.skills.get(name)
        if skill is None:
            raise KeyError(f"no skill named {name!r}")
        result = self.results.get(name)
        if result is None or not result.loads:
            raise PermissionError(f"{name} does not load: its eval has not passed")
        return Loaded(
            name=name,
            body=skill.body,
            quotes=len(skill.quotes),
            characters=len(skill.body),
            behavior=result.behavior.status,
        )


class LoadSkill(StrictModel):
    """The tool's one parameter, bounded to the names the catalog holds."""

    name: str = Field(
        pattern=r"^[a-z][a-z0-9-]{2,63}$", description="the skill's name, as the catalog lists it"
    )


def load_skill_tool(catalog: Catalog) -> object:
    """A LangChain tool over the catalog. The desk binds it; the name must be one that loads."""
    from langchain_core.tools import StructuredTool

    names = catalog.loadable()

    def run(name: str) -> dict[str, object]:
        if name not in names:
            return {"error": f"{name!r} is not a skill that loads; choose one of {names}"}
        return catalog.load(name).model_dump()

    return StructuredTool.from_function(
        func=run,
        name="load_skill",
        description="Load the body of one skill by name. Names: " + ", ".join(names),
        args_schema=LoadSkill,
    )
