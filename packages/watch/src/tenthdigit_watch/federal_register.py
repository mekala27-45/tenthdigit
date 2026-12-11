"""Read the Federal Register API for a fixed set of searches, with bounded parameters.

Two searches run over a date window: documents that name the Harmonized Tariff Schedule, and
presidential documents that name tariffs. Each search follows the API's next page link for at most
MAX_PAGES pages. The fetch-data workflow stores one file per search under a lock in the data-watch
release; the scheduled watch job runs the same searches for the days since it last looked.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from tenthdigit_core.hashing import sha256_bytes, sha256_file
from tenthdigit_core.lock import Lock, LockEntry, now_utc

from tenthdigit_watch.model import Notice

SOURCE = "federal-register"
RELEASE_TAG = "data-watch"
API = "https://www.federalregister.gov/api/v1/documents.json"
NEXT = (
    "https://www.federalregister.gov/api/v1/documents.json?",
    "https://www.federalregister.gov/api/v1/documents?",
)
FIELDS = ("document_number", "title", "type", "abstract", "publication_date", "agencies", "html_url")
SEARCHES: dict[str, dict[str, str]] = {
    "hts": {"conditions[term]": '"Harmonized Tariff Schedule"'},
    "presidential": {"conditions[term]": "tariff", "conditions[type][]": "PRESDOCU"},
}
PER_PAGE = 200
MAX_PAGES = 10
FIRST_DAY = date(2025, 12, 1)

Getter = Callable[[str], bytes]


def url(search: str, start: date, end: date) -> str:
    if search not in SEARCHES:
        raise ValueError(f"no search named {search}")
    if end < start or (end - start).days > 800:
        raise ValueError("the window runs forward and spans at most 800 days")
    params: list[tuple[str, str]] = list(SEARCHES[search].items())
    params += [
        ("conditions[publication_date][gte]", start.isoformat()),
        ("conditions[publication_date][lte]", end.isoformat()),
        ("per_page", str(PER_PAGE)),
        ("order", "oldest"),
    ]
    params += [("fields[]", f) for f in FIELDS]
    return f"{API}?{urlencode(params)}"


def collect(get: Getter, search: str, start: date, end: date) -> tuple[list[dict[str, Any]], int]:
    """The rows of one search and the count the API reports, so a short read is visible."""
    results: list[dict[str, Any]] = []
    count = 0
    next_url: str | None = url(search, start, end)
    for n in range(MAX_PAGES):
        if next_url is None:
            break
        page = json.loads(get(next_url))
        if n == 0:
            count = int(page.get("count") or 0)
        results.extend(page.get("results") or [])
        candidate = page.get("next_page_url")
        next_url = candidate if isinstance(candidate, str) and candidate.startswith(NEXT) else None
    return results, count


def notice(row: dict[str, Any]) -> Notice:
    return Notice(
        document_number=row["document_number"],
        title=" ".join((row.get("title") or "").split()),
        type=row.get("type") or "",
        abstract=" ".join((row.get("abstract") or "").split()),
        publication_date=date.fromisoformat(row["publication_date"]),
        agencies=tuple(a.get("slug") or a.get("name") or "" for a in row.get("agencies") or []),
        html_url=row["html_url"],
    )


def notices(rows: list[dict[str, Any]]) -> tuple[Notice, ...]:
    """One notice per document number, oldest first."""
    by_number = {r["document_number"]: notice(r) for r in rows}
    return tuple(sorted(by_number.values(), key=lambda n: (n.publication_date, n.document_number)))


def read(folder: Path) -> tuple[Notice, ...]:
    rows: list[dict[str, Any]] = []
    for path in sorted(folder.glob("fr-*.json")):
        rows.extend(json.loads(path.read_text(encoding="utf-8"))["results"])
    return notices(rows)


def fetch(
    get: Getter, folder: Path, lock: Lock, start: date = FIRST_DAY, end: date | None = None
) -> tuple[Lock, list[str]]:
    end = end or date.today()
    folder.mkdir(parents=True, exist_ok=True)
    log: list[str] = []
    for search in SEARCHES:
        rows, count = collect(get, search, start, end)
        body = {
            "search": search,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "count": count,
            "results": rows,
        }
        raw = (json.dumps(body, indent=1, sort_keys=True) + "\n").encode("utf-8")
        stored = folder / f"fr-{search}.json"
        stored.write_bytes(raw)
        lock = lock.with_entry(
            LockEntry(
                name=f"fr-{search}",
                source_url=url(search, start, end),
                size=len(raw),
                sha256=sha256_bytes(raw),
                fetched_at=now_utc(),
                stored_as=stored.name,
                stored_size=stored.stat().st_size,
                stored_sha256=sha256_file(stored),
                meta={
                    "documents": str(len(rows)),
                    "count": str(count),
                    "start": start.isoformat(),
                    "end": end.isoformat(),
                },
            )
        )
        short = "" if len(rows) >= count else f", short of the {count} the API reports"
        log.append(f"fr-{search}: {len(rows)} documents from {start} to {end}{short}")
    return lock, log
