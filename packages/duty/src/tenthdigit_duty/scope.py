"""Scope rules for chapter 99 measures, read from the U.S. notes to subchapter III and cited.

A chapter 99 line often says only that its scope is "as provided for in" a note. The rules in
rules/scope/ quote the note word for word and say in plain fields what the quote says: the origins
it covers, the rate, the headings whose goods it leaves out, and any window of entry dates or end.

The quotes are checked against the chapter 99 PDF of one release by scripts/build_scope_sources.py,
which writes sources.json beside the rules: the release, the digest of the PDF and where each quote
was found. load() refuses a rule whose quote is not in sources.json, so a rule with no source does not
load. The unit tests and the engine read only the rules and sources.json, with no network and no PDF.
"""

from __future__ import annotations

import json
import re
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Literal

import yaml
from pydantic import Field, model_validator
from tenthdigit_core.model import StrictModel

Fact = Literal["donation", "informational", "usmca", "potash", "energy", "transshipped", "in_transit"]

_CODE = re.compile(r"\d{4}\.\d{2}\.\d{2}")
_SUFFIX = re.compile(r"\d{2}")
_PERCENT = re.compile(r"^(\d+(?:\.\d+)?)%$")


def digits(code: str) -> str:
    return code.replace(".", "")


def list_codes(text: str) -> tuple[str, ...]:
    """The tariff codes in a list as the PDF prints it, digits only.

    A list may run its codes together, as in 4403.22.014403.21.01. A code is eight digits with its
    dots, and takes two more digits only when what follows them does not start the next code.
    """
    found: list[str] = []
    i = 0
    while i < len(text):
        m = _CODE.match(text, i)
        if not m:
            i += 1
            continue
        end = m.end()
        tail = _SUFFIX.match(text, end)
        if tail and not _CODE.match(text, end):
            end = tail.end()
        found.append(digits(text[m.start() : end]))
        i = end
    return tuple(found)


def covers(listed: tuple[str, ...], code: str) -> bool:
    """A listed eight digit code covers every line under it; a listed ten digit code covers itself."""
    code = digits(code)
    return any(code == c or (len(c) == 8 and code.startswith(c)) for c in listed)


class MeasureScope(StrictModel):
    line: str
    note: str
    origins: tuple[str, ...] = ()
    rate: str | None = None
    except_lines: tuple[str, ...] = ()
    entered_from: date | None = None
    entered_before: date | None = None
    ends: date | None = None
    quote: str = Field(min_length=40)

    @model_validator(mode="after")
    def _says_something(self) -> MeasureScope:
        if not self.origins and self.ends is None:
            raise ValueError(f"{self.line}: a rule must name origins or an end")
        if self.rate is not None and not _PERCENT.match(self.rate):
            raise ValueError(f"{self.line}: rate must read like 25%")
        if self.rate is not None and self.rate not in self.quote:
            raise ValueError(f"{self.line}: the quote does not state the rate {self.rate}")
        return self

    def ad_valorem(self) -> Decimal | None:
        if self.rate is None:
            return None
        m = _PERCENT.match(self.rate)
        assert m is not None
        return Decimal(m.group(1)) / 100


class Exemption(StrictModel):
    line: str
    fact: Fact | None = None
    says: str | None = None
    note: str | None = None
    list_quote: str | None = None

    @model_validator(mode="after")
    def _one_kind(self) -> Exemption:
        as_fact = self.fact is not None and self.says is not None
        as_list = self.note is not None and self.list_quote is not None
        if as_fact == as_list:
            raise ValueError(f"{self.line}: an exemption is a fact with says, or a note with list_quote")
        if as_list and not self.codes():
            raise ValueError(f"{self.line}: the list quote holds no codes")
        return self

    def codes(self) -> tuple[str, ...]:
        if self.list_quote is None:
            return ()
        return list_codes(self.list_quote.rsplit(":", 1)[-1])


class Rules(StrictModel):
    release: str
    document: str
    read: date
    measures: tuple[MeasureScope, ...]
    exemptions: tuple[Exemption, ...] = ()

    def quotes(self) -> list[tuple[str, str]]:
        out = [(m.line, m.quote) for m in self.measures]
        out += [(e.line, e.list_quote) for e in self.exemptions if e.list_quote is not None]
        return out


class FoundQuote(StrictModel):
    line: str
    at: int = Field(ge=0)
    text: str


class Sources(StrictModel):
    release: str
    document: str
    sha256: str
    quotes: tuple[FoundQuote, ...]


def read_rules(path: Path) -> Rules:
    return Rules.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def build(rules: Rules, text: str, release: str, sha256: str) -> Sources:
    """Find every quote in the folded text of the document, or fail naming each one that is missing."""
    if release != rules.release:
        raise ValueError(f"the rules were read from {rules.release}, the document is {release}")
    missing = [line for line, quote in rules.quotes() if quote not in text]
    if missing:
        raise ValueError("these quotes are not in the document: " + ", ".join(missing))
    found = tuple(FoundQuote(line=line, at=text.index(quote), text=quote) for line, quote in rules.quotes())
    return Sources(release=release, document=rules.document, sha256=sha256, quotes=found)


def write_sources(sources: Sources, path: Path) -> None:
    path.write_text(json.dumps(json.loads(sources.model_dump_json()), indent=1) + "\n", encoding="utf-8")


def agrees(rules: Rules, sources: Sources) -> list[str]:
    problems: list[str] = []
    if sources.release != rules.release:
        problems.append(f"sources.json is for {sources.release}, the rules for {rules.release}")
    found = {(q.line, q.text) for q in sources.quotes}
    for line, quote in rules.quotes():
        if (line, quote) not in found:
            problems.append(f"{line}: the quote is not in sources.json")
    return problems


class Book:
    """Loaded rules, keyed by the digits of the line."""

    def __init__(self, rules: Rules) -> None:
        self.release = rules.release
        self._measures = {digits(m.line): m for m in rules.measures}
        self._exemptions = {digits(e.line): e for e in rules.exemptions}

    def measure(self, code: str) -> MeasureScope | None:
        return self._measures.get(digits(code))

    def exemption(self, code: str) -> Exemption | None:
        return self._exemptions.get(digits(code))


def load(rules_path: Path, sources_path: Path) -> Book:
    rules = read_rules(rules_path)
    if not sources_path.exists():
        raise ValueError(f"{sources_path} is missing; no scope rule loads without its source")
    sources = Sources.model_validate_json(sources_path.read_text(encoding="utf-8"))
    problems = agrees(rules, sources)
    if problems:
        raise ValueError("; ".join(problems))
    return Book(rules)
