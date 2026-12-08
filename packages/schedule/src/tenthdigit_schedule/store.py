"""The as of store: one table of line versions, readable as of any date or any release.

A version opens when a line first appears or any of its fields changes, and closes at the start of
the release that changes or removes it. Releases are ordered by start date and then by name, and
numbered from one. A version is in force on day d when valid_from <= d < valid_to, and is part of
release k when from_seq <= k < to_seq. Two releases that start on the same day leave the earlier
one's changes as versions of zero length: they are kept for the diff and history, and an as of
lookup never returns them.

The store is written as Parquet files named by digest and read with DuckDB. Each query is one SQL
statement in the sql folder.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from importlib.resources import files
from pathlib import Path
from typing import Any

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
from tenthdigit_core.hashing import sha256_file

from tenthdigit_schedule.fetch import Release
from tenthdigit_schedule.lines import Line, ReadRelease, read_release

VERSION_SCHEMA = pa.schema(
    [
        ("code", pa.string()),
        ("display", pa.string()),
        ("heading", pa.string()),
        ("level", pa.int8()),
        ("indent", pa.int8()),
        ("description", pa.string()),
        ("path", pa.string()),
        ("units", pa.string()),
        ("general", pa.string()),
        ("special", pa.string()),
        ("other", pa.string()),
        ("footnotes", pa.string()),
        ("additional_duties", pa.string()),
        ("quota_quantity", pa.string()),
        ("fingerprint", pa.string()),
        ("release", pa.string()),
        ("valid_from", pa.date32()),
        ("valid_to", pa.date32()),
        ("from_seq", pa.int32()),
        ("to_seq", pa.int32()),
        ("closed_by", pa.string()),
    ]
)
RELEASE_SCHEMA = pa.schema(
    [
        ("seq", pa.int32()),
        ("release", pa.string()),
        ("title", pa.string()),
        ("valid_from", pa.date32()),
        ("source_rows", pa.int32()),
        ("lines", pa.int32()),
        ("groups", pa.int32()),
        ("quarantined", pa.int32()),
        ("reconciled", pa.bool_()),
        ("source_sha256", pa.string()),
    ]
)
QUARANTINE_SCHEMA = pa.schema(
    [("release", pa.string()), ("position", pa.int32()), ("htsno", pa.string()), ("reason", pa.string())]
)


def _sql(name: str) -> str:
    return files("tenthdigit_schedule").joinpath("sql", f"{name}.sql").read_text(encoding="utf-8")


@dataclass
class _Open:
    line: Line
    release: str
    valid_from: date
    from_seq: int


def build(
    releases: Iterable[tuple[Release, Sequence[dict[str, object]], str]],
) -> tuple[pa.Table, pa.Table, pa.Table]:
    """Line versions, releases and quarantine from releases in any order, each with its rows and digest."""
    ordered = sorted(releases, key=lambda item: (item[0].start, item[0].name))
    versions: list[dict[str, Any]] = []
    release_rows: list[dict[str, Any]] = []
    quarantine: list[dict[str, Any]] = []
    open_lines: dict[str, _Open] = {}

    def close(code: str, valid_to: date, to_seq: int, by: str) -> None:
        o = open_lines.pop(code)
        versions.append(_record(o, valid_to, to_seq, by))

    for seq, (release, rows, digest) in enumerate(ordered, start=1):
        read: ReadRelease = read_release(list(rows))
        release_rows.append(
            {
                "seq": seq,
                "release": release.name,
                "title": release.title,
                "valid_from": release.start,
                "source_rows": read.source_rows,
                "lines": len(read.lines),
                "groups": read.groups,
                "quarantined": len(read.quarantined),
                "reconciled": read.reconciles(),
                "source_sha256": digest,
            }
        )
        quarantine.extend(
            {"release": release.name, "position": q.position, "htsno": q.htsno, "reason": q.reason}
            for q in read.quarantined
        )
        current = {line.code: line for line in read.lines}
        for code in list(open_lines):
            if code not in current:
                close(code, release.start, seq, release.name)
        for code, line in current.items():
            existing = open_lines.get(code)
            if existing is not None and existing.line.fingerprint() == line.fingerprint():
                continue
            if existing is not None:
                close(code, release.start, seq, release.name)
            open_lines[code] = _Open(line=line, release=release.name, valid_from=release.start, from_seq=seq)
    for o in open_lines.values():
        versions.append(_record(o, None, None, None))
    versions.sort(key=lambda v: (v["code"], v["from_seq"]))
    return (
        pa.Table.from_pylist(versions, schema=VERSION_SCHEMA),
        pa.Table.from_pylist(release_rows, schema=RELEASE_SCHEMA),
        pa.Table.from_pylist(quarantine, schema=QUARANTINE_SCHEMA),
    )


def _record(o: _Open, valid_to: date | None, to_seq: int | None, by: str | None) -> dict[str, Any]:
    line = o.line
    return {
        "code": line.code,
        "display": line.display,
        "heading": line.heading,
        "level": line.level,
        "indent": line.indent,
        "description": line.description,
        "path": json.dumps(list(line.path), ensure_ascii=False),
        "units": json.dumps(list(line.units), ensure_ascii=False),
        "general": line.general,
        "special": line.special,
        "other": line.other,
        "footnotes": line.footnotes,
        "additional_duties": line.additional_duties,
        "quota_quantity": line.quota_quantity,
        "fingerprint": line.fingerprint(),
        "release": o.release,
        "valid_from": o.valid_from,
        "valid_to": valid_to,
        "from_seq": o.from_seq,
        "to_seq": to_seq,
        "closed_by": by,
    }


def write(folder: Path, versions: pa.Table, releases: pa.Table, quarantine: pa.Table) -> dict[str, str]:
    """Write the three tables and a manifest of their digests. Returns name to digest."""
    folder.mkdir(parents=True, exist_ok=True)
    digests: dict[str, str] = {}
    for name, table in (("line_versions", versions), ("releases", releases), ("quarantine", quarantine)):
        path = folder / f"{name}.parquet"
        pq.write_table(table, path, compression="zstd")
        digests[name] = sha256_file(path)
    (folder / "store.json").write_text(json.dumps(digests, indent=1) + "\n", encoding="utf-8")
    return digests


class Store:
    """Read only queries over a written store."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.db = duckdb.connect(":memory:")
        for name in ("line_versions", "releases", "quarantine"):
            path = (folder / f"{name}.parquet").as_posix()
            self.db.execute(f"CREATE VIEW {name} AS SELECT * FROM read_parquet('{path}')")

    def _rows(self, sql: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        cursor = self.db.execute(sql, params)
        names = [d[0] for d in cursor.description]
        return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]

    def line_as_of(self, code: str, as_of: date) -> dict[str, Any] | None:
        rows = self._rows(_sql("line_as_of"), {"code": code.replace(".", ""), "as_of": as_of})
        if len(rows) > 1:
            raise AssertionError(f"{code} has {len(rows)} versions in force on {as_of}")
        return rows[0] if rows else None

    def is_valid(self, code: str, as_of: date) -> bool:
        return self.line_as_of(code, as_of) is not None

    def history(self, code: str) -> list[dict[str, Any]]:
        return self._rows(_sql("history"), {"code": code.replace(".", "")})

    def children(self, heading: str, as_of: date) -> list[dict[str, Any]]:
        return self._rows(_sql("children"), {"prefix": heading.replace(".", ""), "as_of": as_of})

    def releases(self) -> list[dict[str, Any]]:
        return self._rows(_sql("releases"), {})

    def release_seq(self, name: str) -> int:
        rows = self._rows(_sql("release_seq"), {"release": name})
        if not rows:
            raise KeyError(f"the store has no release {name!r}")
        return int(rows[0]["seq"])

    def diff(self, before: str, after: str) -> list[dict[str, Any]]:
        """Lines added, removed or changed between two releases, one row per code."""
        return self._rows(
            _sql("diff"), {"before": self.release_seq(before), "after": self.release_seq(after)}
        )

    def code_presence(self, codes: list[str], as_of: date) -> dict[str, dict[str, Any]]:
        rows = self._rows(_sql("code_presence"), {"codes": sorted(set(codes)), "as_of": as_of})
        return {r["code"]: r for r in rows}

    def count_in_release(self, name: str) -> int:
        rows = self._rows(_sql("count_in_release"), {"seq": self.release_seq(name)})
        return int(rows[0]["lines"])
