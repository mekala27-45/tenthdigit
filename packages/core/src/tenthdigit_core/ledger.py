"""The evidence ledger: one entry per capability, and nothing claimed that it does not hold.

Every capability either ran and left an evidence file, or the ledger says local only or not built.
A ran or local only entry must name an evidence file that exists. A ran entry must name the
workflow run that produced it, because ran means it ran where the secrets live, not in the session.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import Field, model_validator

from tenthdigit_core.model import StrictModel

Status = Literal["ran", "local only", "not built"]


class Capability(StrictModel):
    id: str
    title: str
    phase: int = Field(ge=1, le=5)
    status: Status
    date: str | None = None
    workflow_run: str | None = None
    evidence: str | None = None
    numbers: dict[str, float | int | str] = Field(default_factory=dict)
    note: str | None = None

    @model_validator(mode="after")
    def _consistent(self) -> Capability:
        if self.status == "not built":
            if self.evidence or self.numbers:
                raise ValueError(f"{self.id}: a capability that is not built carries no evidence or numbers")
            return self
        if not self.evidence:
            raise ValueError(f"{self.id}: status {self.status!r} needs an evidence file")
        if not self.date:
            raise ValueError(f"{self.id}: status {self.status!r} needs a date")
        if self.status == "ran" and not self.workflow_run:
            raise ValueError(f"{self.id}: status 'ran' needs the workflow run that produced it")
        if self.status == "local only" and not self.note:
            raise ValueError(f"{self.id}: status 'local only' needs a note that says why")
        return self


class Ledger(StrictModel):
    capabilities: list[Capability]

    def get(self, capability_id: str) -> Capability:
        for c in self.capabilities:
            if c.id == capability_id:
                return c
        raise KeyError(f"the ledger has no capability {capability_id!r}")


def load(path: Path, root: Path | None = None) -> Ledger:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    ledger = Ledger.model_validate({"capabilities": data.get("capabilities", [])})
    ids = [c.id for c in ledger.capabilities]
    repeated = sorted({i for i in ids if ids.count(i) > 1})
    if repeated:
        raise ValueError(f"the ledger repeats capabilities: {repeated}")
    if root is not None:
        missing = [
            f"{c.id}: {c.evidence}"
            for c in ledger.capabilities
            if c.evidence and not (root / c.evidence).exists()
        ]
        if missing:
            raise ValueError("ledger entries name evidence files that do not exist:\n" + "\n".join(missing))
    return ledger
