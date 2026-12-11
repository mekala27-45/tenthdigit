"""The registered plan and its digest. The digest is stored once, when the plan is registered. A
later change to the plan must come with a dated deviation that names the new digest."""

from __future__ import annotations

import json
import re
from pathlib import Path

from tenthdigit_core.hashing import sha256_file

DEVIATION = re.compile(r"^## (\d{4}-\d{2}-\d{2}) .*?^digest: ([0-9a-f]{64})$", re.M | re.S)


def registered(record: Path) -> dict[str, str]:
    data: dict[str, str] = json.loads(record.read_text(encoding="utf-8"))
    if not re.fullmatch(r"[0-9a-f]{64}", data.get("sha256", "")):
        raise ValueError("the plan record holds no digest")
    return data


def deviations(path: Path) -> list[tuple[str, str]]:
    """Each dated deviation and the plan digest it names, oldest first."""
    if not path.exists():
        return []
    return [(m.group(1), m.group(2)) for m in DEVIATION.finditer(path.read_text(encoding="utf-8"))]


def check(plan: Path, record: Path, log: Path) -> str:
    """The digest the plan has now, if it is the registered one or the one the last deviation names."""
    now = sha256_file(plan)
    held = registered(record)
    named = deviations(log)
    allowed = named[-1][1] if named else held["sha256"]
    if now != allowed:
        raise ValueError("the plan changed with no dated deviation that names its digest")
    if any(day < held["registered"] for day, _ in named):
        raise ValueError("a deviation is dated before the plan was registered")
    return now
