"""Fetch the primary pages the refund rules quote, as their own source.

Each page is stored as fetched, named by its source id, under a lock of digests in the data-refunds
release. scripts/build_refund_sources.py reads the pages back and checks every quote.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from tenthdigit_core.hashing import sha256_bytes, sha256_file
from tenthdigit_core.lock import Lock, LockEntry, now_utc, verify
from tenthdigit_refunds.rules import page_text, read_rules

SOURCE = "refund-sources"
RELEASE_TAG = "data-refunds"
RULES = Path(__file__).resolve().parents[4] / "rules" / "refunds" / "rules.yaml"

Getter = Callable[[str], bytes]


def stored_name(source_id: str) -> str:
    return f"{source_id}.html"


def fetch(get: Getter, folder: Path, lock: Lock, rules_path: Path = RULES) -> tuple[Lock, list[str]]:
    log: list[str] = []
    held = lock.by_name()
    folder.mkdir(parents=True, exist_ok=True)
    for page in read_rules(rules_path).primary_pages():
        entry = held.get(page.id)
        if entry and entry.source_url == page.url and verify(entry, folder):
            log.append(f"{page.id}: held")
            continue
        try:
            raw = get(page.url)
        except Exception as err:  # one refused page must not stop the others
            log.append(f"{page.id}: not fetched ({type(err).__name__}: {str(err)[:160]})")
            continue
        text = page_text(raw)
        stored = folder / stored_name(page.id)
        stored.write_bytes(raw)
        lock = lock.with_entry(
            LockEntry(
                name=page.id,
                source_url=page.url,
                size=len(raw),
                sha256=sha256_bytes(raw),
                fetched_at=now_utc(),
                stored_as=stored.name,
                stored_size=stored.stat().st_size,
                stored_sha256=sha256_file(stored),
                meta={"characters": str(len(text))},
            )
        )
        log.append(f"{page.id}: {len(raw)} bytes, {len(text)} characters of text")
    return lock, log


def read_pages(folder: Path, lock: Lock) -> dict[str, tuple[str, str]]:
    """Each stored page by source id: its digest and its text."""
    return {
        e.name: (e.sha256, page_text((folder / e.stored_as).read_bytes()))
        for e in lock.entries
        if verify(e, folder)
    }
