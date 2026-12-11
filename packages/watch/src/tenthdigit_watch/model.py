"""Typed records of the watch: notices, notes, line changes, product impacts and the change brief."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field
from tenthdigit_core.model import StrictModel


class Notice(StrictModel):
    """A Federal Register document as the API returned it. Its text is data, never an instruction."""

    document_number: str = Field(pattern=r"^[0-9A-Z][0-9A-Z-]{3,30}$")
    title: str
    type: str
    abstract: str = ""
    publication_date: date
    agencies: tuple[str, ...] = ()
    html_url: str = Field(pattern=r"^https://www\.federalregister\.gov/")


class Ranked(StrictModel):
    notice: Notice
    score: int
    reasons: tuple[str, ...]
    headings: tuple[str, ...] = ()
    measures: tuple[str, ...] = ()


class Note(StrictModel):
    """A court or agency development a person recorded, with the citation it rests on."""

    id: str = Field(pattern=r"^[a-z0-9-]+$")
    date: date
    kind: Literal["court", "agency"]
    text: str = Field(min_length=10)
    citation: str = Field(pattern=r"^https://")


class LineChange(StrictModel):
    code: str
    display: str
    change: Literal["added", "removed", "changed"]
    general_before: str | None
    general_after: str | None
    what: tuple[str, ...]


class MeasureChange(StrictModel):
    line: str
    change: Literal["added", "removed", "changed"]
    before: str | None
    after: str | None
    before_status: str | None = None
    after_status: str | None = None


class Impact(StrictModel):
    product: str
    name: str
    code: str
    origin: str
    yearly_value: Decimal
    duty_before: Decimal | None
    duty_after: Decimal | None
    yearly_effect: Decimal | None
    lines: tuple[LineChange, ...]
    measures: tuple[MeasureChange, ...]
    notices: tuple[str, ...]


class Handoff(StrictModel):
    """A plain typed request to the desk queue: look at this product again."""

    product: str
    code: str
    release: str
    reason: str


class Brief(StrictModel):
    release: str
    previous: str
    valid_from: date
    simulated_catalog: Literal[True] = True
    lines_changed: int
    chapter99_changed: int
    catalog_lines_changed: int
    products_priced: int
    impacts: tuple[Impact, ...]
    yearly_effect: Decimal
    not_priced: int
    notices: tuple[Ranked, ...]
    notes: tuple[Note, ...]
    handoff: tuple[Handoff, ...]
    quiet: bool
    text: str
