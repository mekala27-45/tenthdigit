"""A schedule store, a floor, a catalog and a desk on fixture rows, for the desk tests.

The rows are copied from the schedule JSON of release 2026HTSRev24 (tests/fixtures/schedule). The
two release names are the fixture's own: the second drops one stainless steel line, so a house
precedent that names it goes stale.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date
from pathlib import Path
from typing import Any

from langgraph.checkpoint.sqlite import SqliteSaver
from tenthdigit_desk.graph import Desk, DeskConfig
from tenthdigit_desk.memory import Memory
from tenthdigit_desk.reasoners import FloorReasoner, Reasoner
from tenthdigit_models.floor import Floor, FloorConfig
from tenthdigit_schedule import store
from tenthdigit_schedule.fetch import Release
from tenthdigit_skills.catalog import Catalog

ROOT = Path(__file__).resolve().parents[2]
ROWS: list[dict[str, Any]] = json.loads((ROOT / "tests/fixtures/schedule/desk_rows.json").read_text())["rows"]
FIRST = Release("FixtureRev1", "Fixture release 1", date(2026, 1, 1), date(2026, 6, 30))
SECOND = Release("FixtureRev2", "Fixture release 2", date(2026, 7, 1), None)
DROPPED = "7323.93.00"


def build_store(folder: Path) -> store.Store:
    later = [r for r in ROWS if not str(r["htsno"]).startswith(DROPPED)]
    store.write(folder, *store.build([(FIRST, ROWS, "a" * 64), (SECOND, later, "b" * 64)]))
    return store.Store(folder)


def config(**override: Any) -> DeskConfig:
    data = json.loads((ROOT / "config" / "desk.json").read_text())
    return DeskConfig.model_validate({**data, **override})


def desk(
    tmp_path: Path,
    reasoners: list[Reasoner] | None = None,
    memory: Memory | None = None,
    **override: Any,
) -> Desk:
    folder = tmp_path / "store"
    if not folder.exists():
        folder.mkdir(parents=True)
        built = build_store(folder)
    else:
        built = store.Store(folder)
    floor = Floor(store=built, config=FloorConfig.load(ROOT / "config" / "floor.json"))
    catalog = Catalog(ROOT / "skills", ROOT / "results" / "skills" / "evals.json")
    return Desk(
        floor=floor,
        catalog=catalog,
        config=config(**override),
        reasoners=reasoners or [FloorReasoner()],
        memory=memory or Memory(tmp_path / "memory.json"),
    )


def saver(path: Path) -> SqliteSaver:
    return SqliteSaver(sqlite3.connect(str(path), check_same_thread=False))
