"""The notes file: court and agency developments a person records, each with a citation.

A note with no citation does not load. The watch reads the notes in a brief's window and lists them;
it does not act on them.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from tenthdigit_watch.model import Note


def load(path: Path) -> tuple[Note, ...]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    notes = tuple(Note.model_validate(n) for n in data.get("notes", []))
    seen = [n.id for n in notes]
    if len(seen) != len(set(seen)):
        raise ValueError(f"{path}: a note id repeats")
    return notes
