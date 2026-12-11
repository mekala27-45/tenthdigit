"""Fetch chapter 99, notes included, as its own source.

Chapter 99 holds the temporary measures: the Section 301 lists, the Section 232 lines and the
country measures. The lines are in the schedule store, but which goods a line covers is often set
in a U.S. note to subchapter III, not in the line. The notes are printed in the chapter PDF that the
same file endpoint serves, so this source reuses the notes fetch with one document, under its own
lock and release, and leaves the data-notes release as it is.
"""

from __future__ import annotations

from pathlib import Path

from tenthdigit_core.lock import Lock

from tenthdigit_schedule import notes

SOURCE = "usitc-hts-chapter99"
RELEASE_TAG = "data-chapter99"
DOCUMENTS = ("Chapter 99",)


def fetch(get: notes.Getter, folder: Path, lock: Lock) -> tuple[Lock, list[str]]:
    return notes.fetch(get, folder, lock, documents=DOCUMENTS)


def read_text(folder: Path) -> str:
    return notes.read_text(folder, DOCUMENTS[0])
