"""Lock files: what was fetched, from where, when, and its digest.

Every fetch writes one entry per file. Nothing large is committed: the files live in a GitHub
release and the lock in data/locks names each one by digest. A later run that finds a file already
on disk with the digest the lock names does not fetch it again.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from pydantic import Field

from tenthdigit_core.hashing import sha256_file
from tenthdigit_core.model import StrictModel


class LockEntry(StrictModel):
    name: str
    source_url: str
    size: int = Field(ge=0)
    sha256: str = Field(min_length=64, max_length=64)
    fetched_at: str
    stored_as: str
    stored_size: int = Field(ge=0)
    stored_sha256: str = Field(min_length=64, max_length=64)
    meta: dict[str, str] = Field(default_factory=dict)


class Lock(StrictModel):
    source: str
    release_tag: str
    entries: list[LockEntry] = Field(default_factory=list)

    def by_name(self) -> dict[str, LockEntry]:
        return {e.name: e for e in self.entries}

    def with_entry(self, entry: LockEntry) -> Lock:
        kept = [e for e in self.entries if e.name != entry.name]
        return self.model_copy(update={"entries": sorted([*kept, entry], key=lambda e: e.name)})


def now_utc() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def load(path: Path, *, source: str, release_tag: str) -> Lock:
    if not path.exists():
        return Lock(source=source, release_tag=release_tag)
    lock = Lock.model_validate_json(path.read_text(encoding="utf-8"))
    if lock.source != source:
        raise ValueError(f"{path} is the lock for {lock.source!r}, not {source!r}")
    return lock


def save(lock: Lock, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(json.loads(lock.model_dump_json()), indent=1, ensure_ascii=False)
    path.write_text(text + "\n", encoding="utf-8")


def verify(entry: LockEntry, folder: Path) -> bool:
    """True when the stored file is on disk with the size and digest the lock names."""
    path = folder / entry.stored_as
    return (
        path.exists()
        and path.stat().st_size == entry.stored_size
        and sha256_file(path) == entry.stored_sha256
    )
