"""House precedents: decisions a person approved for this importer, retrieved before anything else.

A house precedent is keyed by the product facts, folded. It is stale when the code it holds is no
longer in force on the as of date of a later case, because a new release changed the line; a stale
precedent is reported and never used.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from datetime import date
from pathlib import Path

from pydantic import Field
from tenthdigit_core.model import StrictModel


class HousePrecedent(StrictModel):
    key: str
    code: str
    approved_by: str
    approved_at: str
    case_id: str
    as_of: date


class Recall(StrictModel):
    precedent: HousePrecedent
    stale: bool


class HouseMemory(StrictModel):
    entries: list[HousePrecedent] = Field(default_factory=list)


def key_of(facts: dict[str, str]) -> str:
    words = re.findall(
        r"[a-z0-9]+", " ".join(facts.get(k, "") for k in ("what", "material", "use", "form")).lower()
    )
    return " ".join(words)


class Memory:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path
        self.data = HouseMemory()
        if path is not None and path.exists():
            self.data = HouseMemory.model_validate_json(path.read_text(encoding="utf-8"))

    def recall(
        self, facts: dict[str, str], as_of: date, in_force: Callable[[str, date], bool]
    ) -> Recall | None:
        key = key_of(facts)
        for entry in reversed(self.data.entries):
            if entry.key == key:
                return Recall(precedent=entry, stale=not in_force(entry.code, as_of))
        return None

    def remember(self, entry: HousePrecedent) -> None:
        self.data.entries.append(entry)
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(json.loads(self.data.model_dump_json()), indent=1) + "\n")
