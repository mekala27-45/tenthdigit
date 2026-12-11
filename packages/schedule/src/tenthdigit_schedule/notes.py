"""Fetch the legal notes of the chapters the importer's goods fall in, and the general rules.

The schedule JSON carries the lines and their footnotes but not the section and chapter notes or the
General Rules of Interpretation. USITC serves each chapter, notes included, as a PDF from the file
endpoint at hts.usitc.gov, named by release. The release is read from the release list (the one with
no end date), never guessed, and the release name is kept in the lock so a quote can say which
release it came from.

A section's notes are printed at the head of its first chapter, so the list below names those
chapters too. Each PDF is stored as served; text is read from it with pypdf, page by page, and any
run of white space is folded to one space so that a quote is checked against the words alone.
"""

from __future__ import annotations

import io
import re
from collections.abc import Callable
from pathlib import Path
from urllib.parse import quote

from tenthdigit_core.hashing import sha256_bytes, sha256_file
from tenthdigit_core.lock import Lock, LockEntry, now_utc, verify

from tenthdigit_schedule.fetch import RELEASE_LIST_URL, Release, parse_release_list

SOURCE = "usitc-hts-notes"
RELEASE_TAG = "data-notes"
FILE_URL = "https://hts.usitc.gov/reststop/file?release={release}&filename={name}"

# The general rules, and the chapters whose notes the six goods families rely on. Chapter 39 opens
# Section VII, 50 opens Section XI, 68 opens Section XIII, 72 opens Section XV and 94 opens Section XX.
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

Getter = Callable[[str], bytes]

_SPACE = re.compile(r"\s+")


def current_release(releases: list[Release]) -> Release:
    open_ended = [r for r in releases if r.end is None]
    if not open_ended:
        raise ValueError("the release list names no release in force")
    return max(open_ended, key=lambda r: r.start)


def stored_name(document: str) -> str:
    return document.lower().replace(" ", "_") + ".pdf"


def fold(text: str) -> str:
    return _SPACE.sub(" ", text).strip()


def pdf_text(raw: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(raw))
    return fold(" ".join(page.extract_text() or "" for page in reader.pages))


def store_document(raw: bytes, document: str, release: Release, folder: Path, url: str) -> LockEntry:
    if not raw.startswith(b"%PDF"):
        raise ValueError(f"{document}: the file endpoint did not return a PDF")
    text = pdf_text(raw)
    if not text:
        raise ValueError(f"{document}: the PDF holds no text")
    folder.mkdir(parents=True, exist_ok=True)
    stored = folder / stored_name(document)
    stored.write_bytes(raw)
    return LockEntry(
        name=document,
        source_url=url,
        size=len(raw),
        sha256=sha256_bytes(raw),
        fetched_at=now_utc(),
        stored_as=stored.name,
        stored_size=stored.stat().st_size,
        stored_sha256=sha256_file(stored),
        meta={"release": release.name, "start": release.start.isoformat(), "characters": str(len(text))},
    )


def fetch(
    get: Getter, folder: Path, lock: Lock, documents: tuple[str, ...] = DOCUMENTS
) -> tuple[Lock, list[str]]:
    """Fetch every document the lock does not hold for the release in force."""
    log: list[str] = []
    release = current_release(parse_release_list(get(RELEASE_LIST_URL)))
    log.append(f"release in force: {release.name}, from {release.start.isoformat()}")
    held = lock.by_name()
    for document in documents:
        entry = held.get(document)
        if entry and entry.meta.get("release") == release.name and verify(entry, folder):
            log.append(f"{document}: held for {release.name}")
            continue
        url = FILE_URL.format(release=quote(release.name), name=quote(document))
        try:
            entry = store_document(get(url), document, release, folder, url)
        except Exception as err:  # one refused file must not stop the others
            log.append(f"{document}: not fetched ({type(err).__name__}: {str(err)[:160]})")
            continue
        lock = lock.with_entry(entry)
        log.append(f"{document}: {entry.size} bytes, {entry.meta['characters']} characters of text")
    return lock, log


def read_text(folder: Path, document: str) -> str:
    return pdf_text((folder / stored_name(document)).read_bytes())
