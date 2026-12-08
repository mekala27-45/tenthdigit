"""Read one release file into schedule lines with their full description path.

A release file is a flat list of rows in schedule order. A numbered row is a line that can be cited
(a heading, a subheading, a tariff line or a statistical suffix). A row with no number is a
description that groups the lines under it, and only appears inside their paths. The indent of a
row places it under the nearest earlier row with a smaller indent; a heading has indent zero.

A row that cannot be read is quarantined with a reason and counted, never dropped.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from tenthdigit_core.hashing import canonical_json, sha256_text

_CODE = re.compile(r"^\d{4}(?:\.\d{2}){0,3}$")


@dataclass(frozen=True)
class Line:
    code: str
    display: str
    level: int
    indent: int
    description: str
    path: tuple[str, ...]
    units: tuple[str, ...]
    general: str
    special: str
    other: str
    footnotes: str
    additional_duties: str
    quota_quantity: str
    position: int

    @property
    def heading(self) -> str:
        return self.code[:4]

    def fingerprint(self) -> str:
        """Every field whose change opens a new version. The position in the file is not one."""
        return sha256_text(
            canonical_json(
                [
                    self.level,
                    self.indent,
                    self.description,
                    list(self.path),
                    list(self.units),
                    self.general,
                    self.special,
                    self.other,
                    self.footnotes,
                    self.additional_duties,
                    self.quota_quantity,
                ]
            )
        )


@dataclass(frozen=True)
class Quarantined:
    position: int
    htsno: str
    reason: str


@dataclass
class ReadRelease:
    lines: list[Line] = field(default_factory=list)
    groups: int = 0
    quarantined: list[Quarantined] = field(default_factory=list)
    source_rows: int = 0

    def reconciles(self) -> bool:
        return len(self.lines) + self.groups + len(self.quarantined) == self.source_rows


def normalize_code(htsno: str) -> str:
    return htsno.replace(".", "")


def display_code(code: str) -> str:
    parts = [code[:4]] + [code[i : i + 2] for i in range(4, len(code), 2)]
    return ".".join(parts)


def _text(value: object) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def read_release(rows: list[dict[str, object]]) -> ReadRelease:
    out = ReadRelease(source_rows=len(rows))
    stack: list[tuple[int, str]] = []
    seen: set[str] = set()
    for position, row in enumerate(rows):
        htsno = _text(row.get("htsno"))
        description = _text(row.get("description"))
        try:
            indent = int(str(row.get("indent", "")).strip())
        except ValueError:
            out.quarantined.append(Quarantined(position, htsno, "indent is not a whole number"))
            continue
        if indent < 0:
            out.quarantined.append(Quarantined(position, htsno, "indent is negative"))
            continue
        while stack and stack[-1][0] >= indent:
            stack.pop()
        path = (*(d for _, d in stack), description)
        stack.append((indent, description))
        if not htsno:
            out.groups += 1
            continue
        if not _CODE.match(htsno):
            out.quarantined.append(Quarantined(position, htsno, "number is not a schedule code"))
            continue
        code = normalize_code(htsno)
        if code in seen:
            out.quarantined.append(Quarantined(position, htsno, "code appears twice in the release"))
            continue
        seen.add(code)
        units_raw = row.get("units") or []
        units = tuple(_text(u) for u in units_raw) if isinstance(units_raw, list) else (_text(units_raw),)
        footnotes = row.get("footnotes") or []
        out.lines.append(
            Line(
                code=code,
                display=display_code(code),
                level=len(code),
                indent=indent,
                description=description,
                path=path,
                units=units,
                general=_text(row.get("general")),
                special=_text(row.get("special")),
                other=_text(row.get("other")),
                footnotes=canonical_json(footnotes),
                additional_duties=_text(row.get("additionalDuties")),
                quota_quantity=_text(row.get("quotaQuantity")),
                position=position,
            )
        )
    return out
