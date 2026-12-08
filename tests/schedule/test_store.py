"""The as of store: versions open and close on change, lookups never return two versions."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from tenthdigit_schedule import store
from tenthdigit_schedule.fetch import Release


def row(htsno: str, indent: int, description: str, general: str = "", other: str = "") -> dict[str, object]:
    return {
        "htsno": htsno,
        "indent": str(indent),
        "description": description,
        "units": [],
        "general": general,
        "special": "",
        "other": other,
        "footnotes": [],
    }


BASIC = [
    row("9403", 0, "Other furniture and parts thereof:"),
    row("", 1, "Wooden furniture of a kind used:"),
    row("9403.60", 2, "Other wooden furniture"),
    row("9403.60.80", 3, "Other", "Free", "40%"),
    row("9403.60.80.81", 4, "Dining tables"),
    row("9403.70", 1, "Furniture of plastics", "Free", "40%"),
]
REV1 = [
    *BASIC[:4],
    row("9403.60.80.81", 4, "Tables for dining"),
    BASIC[5],
    row("9403.70.40", 2, "Of reinforced or laminated plastics", "Free", "40%"),
]
REV2 = [r for r in REV1 if r["htsno"] != "9403.70.40"]


def releases() -> list[tuple[Release, list[dict[str, object]], str]]:
    return [
        (Release("2025HTSRev1", "Revision 1", date(2025, 2, 1), None), REV1, "b" * 64),
        (Release("2025HTSBasic", "Basic", date(2025, 1, 1), None), BASIC, "a" * 64),
        (Release("2025HTSRev2", "Revision 2", date(2025, 3, 1), None), REV2, "c" * 64),
    ]


def built(tmp_path: Path) -> store.Store:
    versions, rels, quarantine = store.build(releases())
    store.write(tmp_path, versions, rels, quarantine)
    return store.Store(tmp_path)


def test_a_line_reads_as_of_a_date_before_and_after_its_description_changes(tmp_path: Path) -> None:
    s = built(tmp_path)
    before = s.line_as_of("9403.60.80.81", date(2025, 1, 15))
    after = s.line_as_of("9403608081", date(2025, 2, 1))
    assert before is not None and before["description"] == "Dining tables"
    assert after is not None and after["description"] == "Tables for dining"
    assert before["release"] == "2025HTSBasic" and after["release"] == "2025HTSRev1"


def test_the_path_runs_from_the_heading_through_unnumbered_groups_to_the_line(tmp_path: Path) -> None:
    line = built(tmp_path).line_as_of("9403608081", date(2025, 1, 2))
    assert line is not None
    assert line["path"] == (
        '["Other furniture and parts thereof:", "Wooden furniture of a kind used:", '
        '"Other wooden furniture", "Other", "Dining tables"]'
    )


def test_a_removed_line_is_not_valid_after_the_release_that_removes_it(tmp_path: Path) -> None:
    s = built(tmp_path)
    assert not s.is_valid("9403.70.40", date(2025, 1, 20))
    assert s.is_valid("9403.70.40", date(2025, 2, 20))
    assert not s.is_valid("9403.70.40", date(2025, 3, 1))
    assert [h["closed_by"] for h in s.history("9403.70.40")] == ["2025HTSRev2"]


def test_the_diff_names_added_removed_and_changed_lines(tmp_path: Path) -> None:
    s = built(tmp_path)
    first = {r["code"]: r["change"] for r in s.diff("2025HTSBasic", "2025HTSRev1")}
    assert first == {"9403608081": "changed", "94037040": "added"}
    second = {r["code"]: r["change"] for r in s.diff("2025HTSRev1", "2025HTSRev2")}
    assert second == {"94037040": "removed"}


def test_children_of_a_heading_are_the_lines_under_it_in_force_on_the_date(tmp_path: Path) -> None:
    s = built(tmp_path)
    assert [c["code"] for c in s.children("9403.70", date(2025, 2, 10))] == ["94037040"]
    assert [c["code"] for c in s.children("9403.70", date(2025, 3, 10))] == []


def test_row_counts_reconcile_with_the_source_file(tmp_path: Path) -> None:
    rels = built(tmp_path).releases()
    assert [(r["release"], r["source_rows"], r["lines"], r["groups"]) for r in rels] == [
        (
            "2025HTSBasic",
            6,
            5,
            1,
        ),
        ("2025HTSRev1", 7, 6, 1),
        ("2025HTSRev2", 6, 5, 1),
    ]
    assert all(r["reconciled"] for r in rels)


def test_a_bad_row_is_quarantined_with_a_reason_and_counted(tmp_path: Path) -> None:
    rows = [
        *BASIC,
        row("94.03", 1, "a broken number"),
        row("9403.70", 1, "repeated"),
        {"htsno": "", "indent": "x"},
    ]
    _, rels, quarantine = store.build([(Release("R", "R", date(2025, 1, 1), None), rows, "d" * 64)])
    assert sorted(quarantine["reason"].to_pylist()) == [
        "code appears twice in the release",
        "indent is not a whole number",
        "number is not a schedule code",
    ]
    assert rels["reconciled"].to_pylist() == [True]
    assert rels["quarantined"].to_pylist() == [3]


def test_two_releases_on_the_same_day_leave_one_version_in_force(tmp_path: Path) -> None:
    a = (Release("2026HTSRev3", "3", date(2026, 3, 1), None), [row("9403", 0, "Furniture", "Free")], "e" * 64)
    b = (Release("2026HTSRev4", "4", date(2026, 3, 1), None), [row("9403", 0, "Furniture", "5%")], "f" * 64)
    versions, rels, quarantine = store.build([a, b])
    store.write(tmp_path, versions, rels, quarantine)
    s = store.Store(tmp_path)
    line = s.line_as_of("9403", date(2026, 3, 1))
    assert line is not None and line["general"] == "5%"
    assert len(s.history("9403")) == 2


GENERALS = st.sampled_from(["Free", "2%", "3.5%", "4¢/kg"])
DESCRIPTIONS = st.sampled_from(["Tables", "Chairs", "Lamps"])


@st.composite
def schedules(draw: st.DrawFn) -> list[tuple[Release, list[dict[str, object]], str]]:
    count = draw(st.integers(min_value=1, max_value=6))
    gaps = draw(st.lists(st.integers(min_value=0, max_value=40), min_size=count, max_size=count))
    out = []
    day = date(2024, 1, 1)
    for i, gap in enumerate(gaps):
        day = day + timedelta(days=gap)
        codes = draw(st.sets(st.sampled_from(["9403.10", "9403.20", "9403.30", "9405.11"]), max_size=4))
        rows = [row("9403", 0, "Furniture")]
        rows += [row(c, 1, draw(DESCRIPTIONS), draw(GENERALS)) for c in sorted(codes)]
        out.append((Release(f"R{i:02d}", f"R{i}", day, None), rows, f"{i:064d}"))
    return out


@settings(max_examples=60, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(schedules(), st.integers(min_value=0, max_value=260))
def test_an_as_of_lookup_never_returns_two_versions(
    tmp_path: Path, schedule: list[tuple[Release, list[dict[str, object]], str]], offset: int
) -> None:
    versions, rels, quarantine = store.build(schedule)
    folder = tmp_path / f"s{abs(hash((len(schedule), offset)))}"
    store.write(folder, versions, rels, quarantine)
    s = store.Store(folder)
    day = date(2024, 1, 1) + timedelta(days=offset)
    for code in ["9403", "9403.10", "9403.20", "9403.30", "9405.11"]:
        s.line_as_of(code, day)
    open_count = versions.filter(versions["valid_to"].is_null()).num_rows
    assert open_count == len({r["htsno"] for r in schedule_last(schedule)})


def schedule_last(schedule: list[tuple[Release, list[dict[str, object]], str]]) -> list[dict[str, object]]:
    return sorted(schedule, key=lambda s: (s[0].start, s[0].name))[-1][1]
