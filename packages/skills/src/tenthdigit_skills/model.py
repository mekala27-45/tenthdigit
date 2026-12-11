"""What a skill is made of once it is read from disk."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field
from tenthdigit_core.model import StrictModel

Kind = Literal["family", "procedure"]


class Meta(StrictModel):
    """The metadata block of the frontmatter."""

    kind: Kind
    headings: list[str] = Field(default_factory=list)
    facts: list[str] = Field(default_factory=list)


class Quote(StrictModel):
    """A quoted passage and the source the skill names for it."""

    source: str
    document: str | None = None
    code: str | None = None
    text: str


class Skill(StrictModel):
    name: str = Field(pattern=r"^[a-z][a-z0-9-]{2,63}$")
    description: str = Field(min_length=40, max_length=1024)
    meta: Meta
    body: str
    quotes: list[Quote]
    codes: list[str]
    path: Path
