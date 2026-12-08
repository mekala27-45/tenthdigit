"""Fetch every revision of the tariff schedule since 2024 from the USITC archive.

The release list at hts.usitc.gov/reststop/releaseList names each release with its start and end
date. The export endpoint there returns only the current release whatever is asked, so each revision
is read from the archive files on usitc.gov instead. The archive page is paged; each row carries a
link naming the release (most rows use a download address, some a view address) and, after it, the
JSON file for that release. File names are read from the page, never guessed.

Each file is stored gzipped as <release>.json.gz. The lock records the digest of the bytes as served
and of the stored file.
"""

from __future__ import annotations

import gzip
import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date, datetime
from html import unescape
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse

from tenthdigit_core.hashing import sha256_bytes, sha256_file
from tenthdigit_core.lock import Lock, LockEntry, now_utc, verify

RELEASE_LIST_URL = "https://hts.usitc.gov/reststop/releaseList"
ARCHIVE_URL = "https://www.usitc.gov/harmonized_tariff_information/hts/archive/list"
SOURCE = "usitc-hts"
RELEASE_TAG = "data-schedule"
FIRST_DAY = date(2024, 1, 1)
# The release list carries the name of the staff member who published each release. It is not needed
# and is not kept.
DROPPED_FIELDS = ("creator",)

Getter = Callable[[str], bytes]

_HREF = re.compile(r'href="([^"]+)"')


@dataclass(frozen=True)
class Release:
    name: str
    title: str
    start: date
    end: date | None


def parse_date(text: str | None) -> date | None:
    if not text:
        return None
    return datetime.strptime(text, "%m/%d/%Y").date()


def parse_release_list(raw: bytes) -> list[Release]:
    releases: list[Release] = []
    for item in json.loads(raw):
        start = parse_date(item.get("releaseStartDate"))
        if start is None:
            continue
        releases.append(
            Release(
                name=str(item["name"]),
                title=str(item.get("title") or item["name"]),
                start=start,
                end=parse_date(item.get("releaseEndDate")),
            )
        )
    return sorted(releases, key=lambda r: (r.start, r.name))


def clean_release_list(raw: bytes) -> bytes:
    items = json.loads(raw)
    for item in items:
        for field in DROPPED_FIELDS:
            item.pop(field, None)
    return json.dumps(items, indent=1, ensure_ascii=False).encode("utf-8")


def archive_links(page_html: str, base: str = ARCHIVE_URL) -> dict[str, str]:
    """Release name to JSON file address, read from one archive page in row order."""
    links: dict[str, str] = {}
    current: str | None = None
    for href in (unescape(h) for h in _HREF.findall(page_html)):
        parsed = urlparse(href)
        if parsed.netloc == "hts.usitc.gov" and "release" in parse_qs(parsed.query):
            current = parse_qs(parsed.query)["release"][0]
        elif href.lower().endswith(".json") and current is not None:
            links.setdefault(current, urljoin(base, href))
            current = None
    return links


def find_archive_files(get: Getter, wanted: set[str], max_pages: int = 30) -> dict[str, str]:
    found: dict[str, str] = {}
    for page in range(max_pages):
        url = ARCHIVE_URL if page == 0 else f"{ARCHIVE_URL}?page={page}"
        links = archive_links(get(url).decode("utf-8", errors="replace"))
        if not links:
            break
        found.update({k: v for k, v in links.items() if k in wanted})
        if wanted <= found.keys():
            break
    return found


def releases_since(releases: Iterable[Release], first_day: date = FIRST_DAY) -> list[Release]:
    """Releases in force on or after the first day: started after it, or still open on it."""
    return [r for r in releases if r.start >= first_day or r.end is None or r.end > first_day]


def store_release(raw: bytes, release: Release, folder: Path, url: str) -> LockEntry:
    rows = json.loads(raw)
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{release.name}: the archive file is not a list of schedule rows")
    stored = folder / f"{release.name}.json.gz"
    folder.mkdir(parents=True, exist_ok=True)
    stored.write_bytes(gzip.compress(raw, mtime=0))
    return LockEntry(
        name=release.name,
        source_url=url,
        size=len(raw),
        sha256=sha256_bytes(raw),
        fetched_at=now_utc(),
        stored_as=stored.name,
        stored_size=stored.stat().st_size,
        stored_sha256=sha256_file(stored),
        meta={
            "title": release.title,
            "start": release.start.isoformat(),
            "end": release.end.isoformat() if release.end else "",
            "rows": str(len(rows)),
        },
    )


def fetch(
    get: Getter,
    folder: Path,
    lock: Lock,
    *,
    on_stored: Callable[[Path], None] | None = None,
    limit: int | None = None,
) -> tuple[Lock, list[str]]:
    """Fetch what the lock does not already hold on disk. Returns the new lock and what happened."""
    log: list[str] = []
    raw_list = get(RELEASE_LIST_URL)
    cleaned = clean_release_list(raw_list)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "releaseList.json").write_bytes(cleaned)
    releases = releases_since(parse_release_list(raw_list))
    log.append(f"release list: {len(releases)} releases in force since {FIRST_DAY.isoformat()}")
    held = lock.by_name()
    todo = [r for r in releases if not (r.name in held and verify(held[r.name], folder))]
    for r in releases:
        if r.name not in held and (folder / f"{r.name}.json.gz").exists():
            # A file a stopped run uploaded before its lock was written: read it back, do not refetch.
            raw = gzip.decompress((folder / f"{r.name}.json.gz").read_bytes())
            lock = lock.with_entry(store_release(raw, r, folder, "recovered from the release"))
            todo = [t for t in todo if t.name != r.name]
            log.append(f"{r.name}: recovered from a file already on disk")
    if limit is not None:
        todo = todo[:limit]
    if not todo:
        log.append("nothing to fetch: every release is on disk with the digest in the lock")
        return lock, log
    links = find_archive_files(get, {r.name for r in todo})
    for release in todo:
        url = links.get(release.name)
        if url is None:
            log.append(f"{release.name}: no JSON file on the archive pages; not fetched")
            continue
        entry = store_release(get(url), release, folder, url)
        lock = lock.with_entry(entry)
        log.append(
            f"{release.name}: {entry.size} bytes, {entry.meta['rows']} rows, sha256 {entry.sha256[:12]}"
        )
        if on_stored is not None:
            on_stored(folder / entry.stored_as)
    return lock, log


def read_release(folder: Path, name: str) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = json.loads(gzip.decompress((folder / f"{name}.json.gz").read_bytes()))
    return rows
