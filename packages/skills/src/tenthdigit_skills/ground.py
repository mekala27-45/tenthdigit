"""Ground a skill in the schedule: every quote matches its source and every code exists.

The sources are the chapter notes and general rules (the notes fetch) and the schedule lines of the
same release (the schedule fetch). Both are large and live in GitHub releases, so grounding writes
what it found next to each skill, in sources.json: the release, the digest of each document read,
each quote with where it was found, and each code with its description. The unit tests check a
skill against that file; CI rebuilds the file from the releases and fails on any difference.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path

from pydantic import Field
from tenthdigit_core.model import StrictModel

from tenthdigit_skills.model import Skill
from tenthdigit_skills.parse import fold


class Line(StrictModel):
    code: str
    description: str


class FoundQuote(StrictModel):
    source: str
    text: str
    at: int = Field(ge=0)


class Sources(StrictModel):
    skill: str
    release: str
    documents: dict[str, str]
    quotes: list[FoundQuote]
    lines: dict[str, str]


class Schedule:
    """The lines of one release, keyed by code with the dots kept as the schedule writes them."""

    def __init__(self, rows: list[Mapping[str, object]]) -> None:
        self.rows: dict[str, str] = {}
        for row in rows:
            code = str(row.get("htsno") or "").strip()
            if code:
                self.rows.setdefault(code, fold(str(row.get("description") or "")))

    def describe(self, code: str) -> str | None:
        """The line's description, or that of its one child with suffix 00 when it has no row."""
        if code in self.rows:
            return self.rows[code]
        only = f"{code}.00"
        if only in self.rows:
            return self.rows[only]
        return None


def line_text(description: str) -> str:
    return description.rstrip(":").strip()


def problems_with(skill: Skill, texts: Mapping[str, str], schedule: Schedule) -> list[str]:
    problems: list[str] = []
    for quote in skill.quotes:
        if quote.document is not None:
            if quote.document not in texts:
                problems.append(f"{quote.source}: the document was not fetched")
            elif quote.text not in texts[quote.document]:
                problems.append(f"{quote.source}: the quote is not in the document: {quote.text[:80]!r}")
        elif quote.code is not None:
            found = schedule.describe(quote.code)
            if found is None:
                problems.append(f"{quote.source}: no such line")
            elif line_text(found) != line_text(quote.text):
                problems.append(f"{quote.source}: the line reads {found!r}, the skill quotes {quote.text!r}")
    for code in skill.codes:
        if schedule.describe(code) is None:
            problems.append(f"{code}: no such line in the release")
    for heading in skill.meta.headings:
        if schedule.describe(heading) is None:
            problems.append(f"heading {heading}: no such heading in the release")
    return problems


def build(
    skill: Skill,
    texts: Mapping[str, str],
    digests: Mapping[str, str],
    schedule: Schedule,
    release: str,
    extra_codes: list[str],
) -> Sources:
    problems = problems_with(skill, texts, schedule)
    for code in extra_codes:
        if schedule.describe(code) is None:
            problems.append(f"{code}: an eval case names a line that is not in the release")
    if problems:
        raise ValueError(f"{skill.name}: " + "; ".join(problems))
    quotes = [
        FoundQuote(source=q.source, text=q.text, at=texts[q.document].index(q.text))
        for q in skill.quotes
        if q.document is not None
    ]
    codes = sorted(
        {*skill.codes, *skill.meta.headings, *(q.code for q in skill.quotes if q.code), *extra_codes}
    )
    used = sorted({q.document for q in skill.quotes if q.document is not None})
    return Sources(
        skill=skill.name,
        release=release,
        documents={d: digests[d] for d in used},
        quotes=quotes,
        lines={c: d for c in codes if (d := schedule.describe(c)) is not None},
    )


def write(sources: Sources, path: Path) -> None:
    path.write_text(json.dumps(json.loads(sources.model_dump_json()), indent=1, ensure_ascii=False) + "\n")


def read(path: Path) -> Sources:
    return Sources.model_validate_json(path.read_text(encoding="utf-8"))


def agrees(skill: Skill, sources: Sources) -> list[str]:
    """Check a skill against its sources.json, with no network and no data: what CI built still holds."""
    problems: list[str] = []
    found = {(q.source, q.text) for q in sources.quotes}
    for quote in skill.quotes:
        if quote.document is not None and (quote.source, quote.text) not in found:
            problems.append(f"{quote.source}: not in sources.json; rebuild the skill sources")
        if quote.code is not None:
            line = sources.lines.get(quote.code)
            if line is None or line_text(line) != line_text(quote.text):
                problems.append(f"{quote.source}: does not match the line in sources.json")
    for code in [*skill.codes, *skill.meta.headings]:
        if code not in sources.lines:
            problems.append(f"{code}: not in sources.json")
    return problems
