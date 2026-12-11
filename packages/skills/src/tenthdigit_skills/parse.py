"""Read a SKILL.md: frontmatter, body, quotes and the codes it names outside quotes.

A quote is one or more lines that start with "> ", right after a line of the form
"From <source>:" and a blank line. The source is either a document the notes fetch holds (for
example "Chapter 94, note 2" or "General Rules of Interpretation, rule 3") or "line <code>" for a
line of the schedule. Text inside a quote is the source's, so codes inside it are not checked as the
skill's own claims.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from tenthdigit_skills.model import Meta, Quote, Skill

DOCUMENTS = (
    "General Rules of Interpretation",
    "Chapter 39",
    "Chapter 50",
    "Chapter 63",
    "Chapter 68",
    "Chapter 69",
    "Chapter 70",
    "Chapter 72",
    "Chapter 73",
    "Chapter 82",
    "Chapter 94",
)

_SPACE = re.compile(r"\s+")
_FROM = re.compile(r"^From (.+):$")
CODE = re.compile(r"(?<![\d.])(\d{4}\.\d{2}(?:\.\d{2}(?:\.\d{2})?)?)(?![\d])")
HEADING = re.compile(r"\bheadings? (\d{4})\b")


def fold(text: str) -> str:
    return _SPACE.sub(" ", text).strip()


def split_frontmatter(text: str) -> tuple[dict[str, object], str]:
    if not text.startswith("---\n"):
        raise ValueError("a SKILL.md starts with a frontmatter block")
    end = text.find("\n---\n", 4)
    if end < 0:
        raise ValueError("the frontmatter block is not closed")
    front = yaml.safe_load(text[4:end]) or {}
    if not isinstance(front, dict):
        raise ValueError("the frontmatter is not a mapping")
    return front, text[end + 5 :]


def source_of(label: str) -> Quote:
    if label.startswith("line "):
        code = label.removeprefix("line ").strip()
        if not CODE.fullmatch(code) and not re.fullmatch(r"\d{4}", code):
            raise ValueError(f"{label!r} does not name a schedule line")
        return Quote(source=label, code=code, text="")
    for document in DOCUMENTS:
        if label == document or label.startswith(document + ","):
            return Quote(source=label, document=document, text="")
    raise ValueError(f"{label!r} is not a source the notes fetch holds")


def quotes_and_rest(body: str) -> tuple[list[Quote], str]:
    lines = body.splitlines()
    quotes: list[Quote] = []
    rest: list[str] = []
    i = 0
    while i < len(lines):
        match = _FROM.match(lines[i].strip())
        if match and i + 2 < len(lines) and not lines[i + 1].strip() and lines[i + 2].startswith("> "):
            quote = source_of(match.group(1))
            j = i + 2
            parts: list[str] = []
            while j < len(lines) and lines[j].startswith("> "):
                parts.append(lines[j][2:])
                j += 1
            quotes.append(quote.model_copy(update={"text": fold(" ".join(parts))}))
            i = j
            continue
        if lines[i].startswith("> "):
            raise ValueError(f"a quote with no source line before it: {lines[i][:60]!r}")
        rest.append(lines[i])
        i += 1
    return quotes, "\n".join(rest)


def codes_in(text: str) -> list[str]:
    found = set(CODE.findall(text)) | set(HEADING.findall(text))
    return sorted(found)


def read(path: Path) -> Skill:
    front, body = split_frontmatter(path.read_text(encoding="utf-8"))
    name = str(front.get("name", ""))
    if name != path.parent.name:
        raise ValueError(f"{path}: the name {name!r} is not the folder name {path.parent.name!r}")
    quotes, rest = quotes_and_rest(body)
    return Skill(
        name=name,
        description=fold(str(front.get("description", ""))),
        meta=Meta.model_validate(front.get("metadata") or {}),
        body=body.strip() + "\n",
        quotes=quotes,
        codes=codes_in(rest),
        path=path,
    )


def read_all(folder: Path) -> list[Skill]:
    return [read(p) for p in sorted(folder.glob("*/SKILL.md"))]
