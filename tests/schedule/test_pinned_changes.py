"""Three known changes from 2025 and 2026, found by hand in the USITC archive and pinned.

Each was read straight from the two archive files on either side of the change, and the rows are
copied verbatim into tests/fixtures/schedule/pinned_changes.json with the digest of each source file:

1. 9903.01.25 first appears in 2025HTSRev7, in force from 4 April 2025, at the applicable rate plus 10%.
   It is not in 2025HTSRev6.
2. 9903.01.24 reads plus 20% in 2025HTSRev26 and plus 10% in 2025HTSRev27, in force from 7 November 2025.
3. 9903.03.01 first appears in 2026HTSRev4, in force from 25 February 2026, at the applicable rate plus
   10%. It is not in 2026HTSRev3.

The second test reads the same three changes from the full store where it has been built (the
build-warehouse workflow), and checks every release reconciles with the row count in its lock.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest
from tenthdigit_schedule import store
from tenthdigit_schedule.fetch import Release

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "schedule" / "pinned_changes.json"
STORE = Path(__file__).resolve().parents[2] / "data" / "stores" / "schedule"
LOCK = Path(__file__).resolve().parents[2] / "data" / "locks" / "schedule.lock.json"

PINNED = [
    # code, release before, release after, day before, day after, general before, general after
    (
        "9903.01.25",
        "2025HTSRev6",
        "2025HTSRev7",
        date(2025, 4, 3),
        date(2025, 4, 4),
        None,
        "The duty provided in the applicable subheading + 10%",
    ),
    (
        "9903.01.24",
        "2025HTSRev26",
        "2025HTSRev27",
        date(2025, 11, 6),
        date(2025, 11, 7),
        "The duty provided in the applicable subheading + 20%",
        "The duty provided in the applicable subheading + 10%",
    ),
    (
        "9903.03.01",
        "2026HTSRev3",
        "2026HTSRev4",
        date(2026, 2, 24),
        date(2026, 2, 25),
        None,
        "The duty provided in the applicable subheading + 10%",
    ),
]


def _general(s: store.Store, code: str, day: date) -> str | None:
    line = s.line_as_of(code, day)
    return None if line is None else str(line["general"])


@pytest.mark.parametrize(("code", "before", "after", "day_before", "day_after", "old", "new"), PINNED)
def test_a_pinned_change_reads_one_way_the_day_before_and_the_other_way_on_the_day(
    tmp_path: Path,
    code: str,
    before: str,
    after: str,
    day_before: date,
    day_after: date,
    old: str | None,
    new: str,
) -> None:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    inputs = []
    for name in (before, after):
        meta = data["releases"][name]
        release = Release(name, meta["title"], date.fromisoformat(meta["start"]), None)
        inputs.append((release, data["rows"][name], meta["source_sha256"]))
    store.write(tmp_path, *store.build(inputs))
    s = store.Store(tmp_path)
    assert _general(s, code, day_before) == old
    assert _general(s, code, day_after) == new
    assert {r["code"] for r in s.diff(before, after)} == {code.replace(".", "")}


@pytest.mark.skipif(
    not (STORE / "line_versions.parquet").exists(), reason="the full store is built in a workflow"
)
def test_the_full_store_holds_the_pinned_changes_and_reconciles_every_release() -> None:
    s = store.Store(STORE)
    for code, _, after, day_before, day_after, old, new in PINNED:
        assert _general(s, code, day_before) == old
        assert _general(s, code, day_after) == new
        assert s.line_as_of(code, day_after)["release"] == after  # type: ignore[index]
    lock = {e["name"]: e for e in json.loads(LOCK.read_text(encoding="utf-8"))["entries"]}
    for release in s.releases():
        assert release["reconciled"]
        assert release["source_rows"] == int(lock[release["release"]]["meta"]["rows"])
        assert release["source_sha256"] == lock[release["release"]]["sha256"]
