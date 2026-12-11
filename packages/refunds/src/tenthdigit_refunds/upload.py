"""The upload file for a CAPE declaration: built, validated and written for a person to file.

Nothing here sends anything anywhere. The builder takes the entries the engine routes to one phase,
writes one CSV of entry numbers per 9,999 rows, and validates each file against the cited rules: the
header, one complete entry number per row, nothing else on the row, no duplicates, the row limit.
No check digit is tested, because no check digit rule is cited.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from tenthdigit_core.model import StrictModel
from tenthdigit_refunds.engine import Assessment, Route
from tenthdigit_refunds.rules import Book

RULES = ("file.rows", "file.layout")


class Problem(StrictModel):
    file: str
    row: int | None
    rule: str
    text: str


class UploadFile(StrictModel):
    name: str
    rows: tuple[str, ...]
    text: str


class Upload(StrictModel):
    route: Route
    as_of: date
    files: tuple[UploadFile, ...]
    entries: int
    left_out: tuple[tuple[str, str], ...]
    problems: tuple[Problem, ...]
    rules: tuple[str, ...] = RULES
    secondary: tuple[str, ...] = ()


def render(header: str, rows: list[str]) -> str:
    return "\n".join([header, *rows]) + "\n"


def build(assessments: list[Assessment], route: Route, as_of: date, book: Book) -> Upload:
    """One file per 9,999 entries the engine routes to this phase on this day, each validated."""
    if route not in ("phase_1", "phase_2", "phase_3"):
        raise ValueError(f"no upload file is built for {route}")
    limit = book["file.rows"].limit or 0
    header = book["file.layout"].header or ""
    rows: list[str] = []
    left_out: list[tuple[str, str]] = []
    for a in assessments:
        if a.as_of != as_of:
            raise ValueError(f"{a.entry} was assessed as of {a.as_of}, not {as_of}")
        if a.route != route:
            left_out.append((a.entry, a.why if a.rejected else f"route is {a.route}"))
        elif a.entry in rows:
            left_out.append((a.entry, "listed once already"))
        else:
            rows.append(a.entry)
    chunks = [rows[i : i + limit] for i in range(0, len(rows), limit)] or [[]]
    files = tuple(
        UploadFile(
            name=f"cape-{route}-{as_of}-{n}-of-{len(chunks)}.csv",
            rows=tuple(chunk),
            text=render(header, chunk),
        )
        for n, chunk in enumerate(chunks, start=1)
    )
    problems = tuple(p for f in files for p in validate(f.name, f.text, book))
    return Upload(
        route=route,
        as_of=as_of,
        files=files,
        entries=len(rows),
        left_out=tuple(left_out),
        problems=problems,
        secondary=book.secondary(RULES),
    )


def validate(name: str, text: str, book: Book) -> list[Problem]:
    """Every way a file breaks the cited layout, by row. An empty list means it validates."""
    header = book["file.layout"].header
    length = book["file.layout"].length
    limit = book["file.rows"].limit or 0
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    out: list[Problem] = []
    if not lines or lines[0] != header:
        out.append(Problem(file=name, row=None, rule="file.layout", text=f"the first line is not {header}"))
    body = lines[1:]
    if not body:
        out.append(Problem(file=name, row=None, rule="file.rows", text="the file lists no entry"))
    if len(body) > limit:
        out.append(Problem(file=name, row=None, rule="file.rows", text=f"{len(body)} rows, over {limit}"))
    seen: dict[str, int] = {}
    for n, row in enumerate(body, start=2):
        if "," in row or "\t" in row:
            out.append(
                Problem(file=name, row=n, rule="file.rows", text="the row holds more than an entry number")
            )
        elif len(row) != length or not row.isalnum() or row.upper() != row:
            out.append(
                Problem(file=name, row=n, rule="file.layout", text=f"not an {length} character entry number")
            )
        if row in seen:
            out.append(Problem(file=name, row=n, rule="file.rows", text=f"repeats row {seen[row]}"))
        seen.setdefault(row, n)
    return out


def write(upload: Upload, folder: Path) -> list[Path]:
    """Write the files to a folder for a person to file. Refuses to write a file that does not validate."""
    if upload.problems:
        raise ValueError(f"{len(upload.problems)} problems; nothing written")
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for f in upload.files:
        path = folder / f.name
        path.write_text(f.text, encoding="utf-8")
        out.append(path)
    return out
