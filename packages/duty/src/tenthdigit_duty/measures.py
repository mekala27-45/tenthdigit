"""Read a chapter 99 line: whom it names, what it excepts, and whether its scope lives outside the line.

A chapter 99 line adds a measure on top of the base rate. The engine only reads what the line text
itself says. Three things are read:

    the origins it names     the words after "articles the product of", split on commas, "or" and
                             "and", cut where a condition starts ("as provided", "that", "classified")
    what it excepts          every chapter 99 heading cited after the first "except", ranges expanded
                             over the lines in force that day
    where its scope lives    a line that covers "the subheadings enumerated in" a note, or that names
                             goods ("Potash that is a product of"), depends on a list the line does not
                             carry, so the engine never applies it on its own

A line whose text says the provision was terminated is never applied.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_ARTICLES = re.compile(r"articles the product of (?P<rest>.+)", re.IGNORECASE)
_CUT = re.compile(
    r",?\s+(?:as provided|that\b|classified|entered|which|determined|identified|in which|"
    r"provided for|\[)|,\s*except\b|$",
    re.IGNORECASE,
)
_SPLIT = re.compile(r",\s*(?:or\s+|and\s+)?|\s+or\s+|\s+and\s+")
_HEADING = r"9903\.\d{2}\.\d{2}"
_REFERENCE = re.compile(rf"(?P<start>{_HEADING})(?:\s*[\u2013-]\s*(?P<end>{_HEADING}))?")
_TERMINATED = re.compile(r"provision terminated|terminated as of", re.IGNORECASE)
_ENUMERATED = re.compile(r"subheadings enumerated|enumerated in", re.IGNORECASE)
_NOTE = re.compile(
    r"(?:subdivision\s+(?P<sub>(?:\([a-z0-9]+\))+)\s+(?:of|to)\s+)?(?:U\.S\.\s+)?note\s+(?P<num>\d+)(?P<tail>(?:\([a-z0-9]+\))*)",
    re.IGNORECASE,
)
ANY = "any country"


def fold(name: str) -> str:
    """A name compared by its words alone: case, a leading "the" and stray punctuation dropped."""
    words = re.sub(r"[^\w\s]", " ", name.lower()).split()
    if words and words[0] == "the":
        words = words[1:]
    return " ".join(words)


@dataclass(frozen=True)
class Reading:
    code: str
    origins: tuple[str, ...] | None
    excepts: tuple[str, ...]
    terminated: bool
    enumerated: bool
    conditions: str = field(default="")
    exceptions: str = field(default="")
    note: str = field(default="")

    def names(self, origin: str) -> bool:
        if self.origins is None:
            return False
        wanted = fold(origin)
        return any(o in (ANY, wanted) for o in self.origins)

    def names_specifically(self, origin: str) -> bool:
        return self.origins is not None and fold(origin) in self.origins

    def note_only(self) -> bool:
        """True when nothing after the origin describes the goods: only a note sets the scope."""
        return bool(self.note) and not re.match(r"(?:that|which|in which)\b", self.conditions, re.IGNORECASE)


def origins(description: str) -> tuple[str, ...] | None:
    """The origins a line names, folded, or None when the line names goods rather than articles."""
    match = _ARTICLES.search(description)
    if not match:
        return None
    rest = match.group("rest")
    cut = _CUT.search(rest)
    head = rest[: cut.start()] if cut else rest
    # "Hong Kong, China" is one place; "China, including Hong Kong and Macau" names all three.
    head = re.sub(r"Hong Kong,\s*China", "Hong Kong", head)
    head = re.sub(r",\s*including\s+", ", ", head)
    names = [fold(part) for part in _SPLIT.split(head)]
    if cut and re.match(r",?\s+(?:determined|identified)", rest[cut.start() :], re.IGNORECASE):
        # "any country determined by ..." names whatever a finding names, never every country.
        return tuple(f"{n} as determined" for n in names if n)
    return tuple(n for n in names if n)


def headings(text: str, in_force: list[str]) -> tuple[str, ...]:
    """The chapter 99 headings a text cites, digits only, with each range expanded over the lines in
    force. A range is read over eight digit lines only, so a statistical suffix never widens it."""
    found: list[str] = []
    for match in _REFERENCE.finditer(text):
        start = match.group("start").replace(".", "")
        end = (match.group("end") or match.group("start")).replace(".", "")
        if end == start:
            found.append(start)
            continue
        found.extend(c for c in in_force if len(c) == 8 and start <= c <= end)
    return tuple(dict.fromkeys(found))


def note_cited(conditions: str) -> str:
    """The chapter 99 note a line's conditions cite, as "U.S. note 2(v)", or "" when none is cited."""
    match = _NOTE.search(conditions)
    if not match:
        return ""
    return f"U.S. note {match.group('num')}{match.group('tail') or match.group('sub') or ''}"


def read(code: str, description: str, in_force: list[str]) -> Reading:
    lowered = description.lower()
    at = lowered.find("xcept")
    excepted = headings(description[at:], in_force) if at >= 0 else ()
    match = _ARTICLES.search(description)
    exceptions = ""
    if at >= 0:
        end = match.start() if match and match.start() > at else len(description)
        exceptions = description[max(at - 1, 0) : end].strip(" ,")
    rest = match.group("rest") if match else ""
    cut = _CUT.search(rest)
    after = rest[cut.start() :].strip(" ,") if cut else ""
    return Reading(
        code=code,
        origins=origins(description),
        excepts=tuple(e for e in excepted if e != code),
        terminated=bool(_TERMINATED.search(description)),
        enumerated=bool(_ENUMERATED.search(description)),
        conditions=after,
        exceptions=exceptions,
        note=note_cited(after),
    )
