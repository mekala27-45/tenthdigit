"""Read the Census international trade API for the study, with bounded parameters.

One request per ten digit line of the six families, for every origin and every month from January
2023. The plan names five fields; before any line is fetched, the variable list of the API is read
and the fetch stops if a field is missing, since a renamed field is a deviation from the plan.

The API needs a key for this data set; the variable list needs none. The key comes from the
environment, is added only to the request itself, and is never written to the lock, a log line or an
error. A run can stop at a limit, and the next run goes on from the lock.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from tenthdigit_core.hashing import sha256_bytes, sha256_file
from tenthdigit_core.lock import Lock, LockEntry, now_utc, verify

SOURCE = "census"
RELEASE_TAG = "data-study"
API = "https://api.census.gov/data/timeseries/intltrade/imports/hs"
VARIABLES = f"{API}/variables.json"
FIELDS = {
    "general_value": "GEN_VAL_MO",
    "consumption_value": "CON_VAL_MO",
    "dutiable_value": "DUT_VAL_MO",
    "calculated_duty": "CAL_DUT_MO",
    "first_quantity": "GEN_QY1_MO",
}
KEYS = ("CTY_CODE", "CTY_NAME", "UNIT_QY1")
FIRST_MONTH = "2023-01"
LINE = re.compile(r"\d{10}")
MAX_LINES = 1000

Getter = Callable[[str], bytes]


def url(code: str) -> str:
    if not LINE.fullmatch(code):
        raise ValueError("a line is ten digits")
    params = [
        ("get", ",".join([*KEYS, *FIELDS.values()])),
        ("I_COMMODITY", code),
        ("COMM_LVL", "HS10"),
        ("time", f"from {FIRST_MONTH}"),
    ]
    return f"{API}?{urlencode(params)}"


def missing_fields(variables: bytes) -> list[str]:
    """The fields of the plan, and the keys it needs, that the variable list does not name."""
    names = set(json.loads(variables).get("variables", {}))
    return sorted(v for v in [*KEYS, *FIELDS.values(), "I_COMMODITY", "COMM_LVL", "time"] if v not in names)


def rows(raw: bytes) -> list[dict[str, Any]]:
    """The API answers a table whose first row names the columns, or nothing when a line had no trade."""
    if not raw.strip():
        return []
    try:
        table = json.loads(raw)
    except json.JSONDecodeError:
        if b"<title>Missing Key</title>" in raw:
            raise ValueError("census asks for a key for this data set; set CENSUS_API_KEY") from None
        text = raw[:300].decode("utf-8", errors="replace")
        raise ValueError(f"census answered text, not a table: {text}") from None
    header = table[0]
    return [dict(zip(header, r, strict=True)) for r in table[1:]]


def lines(path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    codes = sorted({c for family in data["families"].values() for c in family})
    if len(codes) > MAX_LINES or not all(LINE.fullmatch(c) for c in codes):
        raise ValueError(f"the line list holds at most {MAX_LINES} ten digit lines")
    return codes


def fetch(
    get: Getter,
    folder: Path,
    lock: Lock,
    codes: list[str],
    *,
    on_stored: Callable[[Path], None] | None = None,
    limit: int | None = None,
) -> tuple[Lock, list[str]]:
    folder.mkdir(parents=True, exist_ok=True)
    variables = get(VARIABLES)
    absent = missing_fields(variables)
    if absent:
        raise ValueError(
            "the variable list does not name " + ", ".join(absent) + "; the plan needs a deviation"
        )
    log = [f"variables: every field of the plan is named ({', '.join(FIELDS.values())})"]
    held = lock.by_name()
    todo = [c for c in codes if not (f"census-{c}" in held and verify(held[f"census-{c}"], folder))]
    if limit is not None:
        todo = todo[:limit]
    log.append(f"{len(codes) - len(todo)} lines held, {len(todo)} to fetch this run")
    for code in todo:
        raw = get(url(code))
        stored = folder / f"census-{code}.json"
        stored.write_bytes(raw)
        found = rows(raw)
        lock = lock.with_entry(
            LockEntry(
                name=f"census-{code}",
                source_url=url(code),
                size=len(raw),
                sha256=sha256_bytes(raw),
                fetched_at=now_utc(),
                stored_as=stored.name,
                stored_size=stored.stat().st_size,
                stored_sha256=sha256_file(stored),
                meta={"rows": str(len(found)), "line": code},
            )
        )
        if on_stored is not None:
            on_stored(stored)
    log.append(f"fetched {len(todo)} lines")
    return lock, log
