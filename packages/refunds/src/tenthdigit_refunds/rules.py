"""Refund rules as cited data, and the check that holds a primary rule to the page it quotes.

rules/refunds/rules.yaml holds the rules. A primary rule quotes a message the customs agency
published; the fetch-data workflow stores each primary page in the data-refunds release, and
scripts/build_refund_sources.py finds every quote on its page and writes sources.json beside the
rules. load() refuses a primary rule whose quote is not in sources.json, so a rule with no source
does not load. A secondary rule loads, and says secondary wherever it is used.
"""

from __future__ import annotations

import html
import json
import re
from datetime import date, timedelta
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from typing import Literal

import yaml
from pydantic import Field, model_validator
from tenthdigit_core.model import StrictModel

Verification = Literal["primary", "secondary"]

_SPACE = re.compile(r"\s+")
_FOLD = str.maketrans(
    {
        "\u2013": "-",
        "\u2014": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00a0": " ",
    }
)


def fold(text: str) -> str:
    """Whitespace, dashes and curly quotes made plain, so a quote matches the page however it prints."""
    return _SPACE.sub(" ", text.translate(_FOLD)).strip()


# Tags that end a run of words. Inline tags such as span join their text with no space, because the
# bulletins split single words across spans.
_BLOCK = frozenset(
    {"p", "div", "br", "li", "ul", "ol", "td", "th", "tr", "table", "title", "section", "article"}
    | {"header", "footer", "h1", "h2", "h3", "h4", "h5", "h6"}
)


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style", "noscript"):
            self._skip += 1
        if tag in _BLOCK:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1
        if tag in _BLOCK:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.parts.append(data)


def page_text(raw: bytes) -> str:
    parser = _Text()
    parser.feed(raw.decode("utf-8", errors="replace"))
    return fold(html.unescape("".join(parser.parts)))


class Source(StrictModel):
    id: str
    title: str
    url: str
    kind: Verification
    published: date


class RatePeriod(StrictModel):
    """A run of quarters at one set of rates, in percent a year, as the notice's table prints it."""

    start: date
    end: date
    underpayment: Decimal
    overpayment: Decimal
    corporate_overpayment: Decimal


class Rule(StrictModel):
    id: str = Field(pattern=r"^[a-z0-9-]+\.[a-z0-9-]+$")
    text: str = Field(min_length=20)
    source: str
    verification: Verification
    quotes: tuple[str, ...] = ()
    effective_from: date
    effective_to: date | None = None
    lines: tuple[str, ...] = ()
    types: tuple[str, ...] = ()
    days: int | None = None
    years: int | None = None
    limit: int | None = None
    header: str | None = None
    length: int | None = None
    paid_from: date | None = None
    paid_to: date | None = None
    outside: tuple[str, ...] = ()
    periods: tuple[RatePeriod, ...] = ()

    @model_validator(mode="after")
    def _primary_quotes(self) -> Rule:
        if self.verification == "primary" and not self.quotes:
            raise ValueError(f"{self.id}: a primary rule quotes its source")
        for before, after in zip(self.periods, self.periods[1:], strict=False):
            if after.start != before.end + timedelta(days=1):
                raise ValueError(f"{self.id}: the rate periods leave a gap or overlap at {after.start}")
        if any(p.end < p.start for p in self.periods):
            raise ValueError(f"{self.id}: a rate period ends before it starts")
        return self


class Rules(StrictModel):
    read: date
    sources: tuple[Source, ...]
    rules: tuple[Rule, ...]

    @model_validator(mode="after")
    def _sources_known(self) -> Rules:
        kinds = {s.id: s.kind for s in self.sources}
        for r in self.rules:
            if r.source not in kinds:
                raise ValueError(f"{r.id}: no source named {r.source}")
            if r.verification == "primary" and kinds[r.source] != "primary":
                raise ValueError(f"{r.id}: a primary rule needs a primary source")
        ids = [r.id for r in self.rules]
        if len(ids) != len(set(ids)):
            raise ValueError("rule ids repeat")
        return self

    def primary_pages(self) -> list[Source]:
        return [s for s in self.sources if s.kind == "primary"]


class Found(StrictModel):
    rule: str
    source: str
    at: int = Field(ge=0)
    text: str


class Sources(StrictModel):
    pages: dict[str, str]
    found: tuple[Found, ...]


def read_rules(path: Path) -> Rules:
    return Rules.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def build(rules: Rules, pages: dict[str, tuple[str, str]]) -> Sources:
    """pages maps a source id to its digest and its page text. Every primary quote must be found."""
    found: list[Found] = []
    missing: list[str] = []
    for r in rules.rules:
        if r.verification != "primary":
            continue
        digest_text = pages.get(r.source)
        for q in r.quotes:
            where = fold(digest_text[1]).find(fold(q)) if digest_text else -1
            if where < 0:
                missing.append(f"{r.id}: {q}")
            else:
                found.append(Found(rule=r.id, source=r.source, at=where, text=q))
    if missing:
        raise ValueError("not on the page: " + "; ".join(missing))
    return Sources(pages={k: v[0] for k, v in sorted(pages.items())}, found=tuple(found))


def write_sources(sources: Sources, path: Path) -> None:
    path.write_text(json.dumps(json.loads(sources.model_dump_json()), indent=1) + "\n", encoding="utf-8")


def problems(rules: Rules, sources: Sources) -> list[str]:
    held = {(f.rule, f.text) for f in sources.found}
    return [
        f"{r.id}: the quote is not in sources.json"
        for r in rules.rules
        if r.verification == "primary"
        for q in r.quotes
        if (r.id, q) not in held
    ]


class Book:
    """The loaded rules, by id."""

    def __init__(self, rules: Rules) -> None:
        self.read = rules.read
        self.by_id = {r.id: r for r in rules.rules}

    def __getitem__(self, rule_id: str) -> Rule:
        return self.by_id[rule_id]

    def secondary(self, ids: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(i for i in ids if self.by_id[i].verification == "secondary")


def load(rules_path: Path, sources_path: Path) -> Book:
    rules = read_rules(rules_path)
    if not sources_path.exists():
        raise ValueError(f"{sources_path} is missing; no primary refund rule loads without its source")
    found = problems(rules, Sources.model_validate_json(sources_path.read_text(encoding="utf-8")))
    if found:
        raise ValueError("; ".join(found))
    return Book(rules)
