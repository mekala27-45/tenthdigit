"""Floor against desk on fixture rows: every row ends in one desk outcome and the tallies add up."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from tenthdigit_bench.records import Precedent

from scripts import floor_vs_desk as fvd
from tests.desk import support

AS_OF = date(2026, 3, 1)


def rows() -> list[Precedent]:
    made = [
        ("stainless steel kitchen ware", "7323930060"),
        ("porcelain plates", "6911101000"),
        ("bowl", "7323930060"),
        ("wooden dining table", "9403608081"),
    ]
    return [
        Precedent(row_id=f"fixture:{i}", source="hscodecomp", split="transfer", description=d, code=c)
        for i, (d, c) in enumerate(made)
    ]


def test_only_rows_under_the_family_headings_are_kept(tmp_path: Path) -> None:
    desk = support.desk(tmp_path)
    headings = fvd.family_headings(desk.catalog)
    assert {"7323", "6911", "9403"} <= headings
    outside = Precedent(
        row_id="x", source="hscodecomp", split="transfer", description="a car", code="8703230000"
    )
    assert fvd.in_families([*rows(), outside], headings) == rows()


def test_each_row_ends_in_one_outcome_and_the_summary_adds_up(tmp_path: Path) -> None:
    desk = support.desk(tmp_path)
    out, ms = fvd.compare(rows(), desk, AS_OF)
    assert ms > 0
    assert [r.outcome for r in out][:3] == ["decided", "to a person", "asked"]
    decided = out[0]
    assert decided.desk == decided.floor == "7323930060"
    summary = fvd.summarize(out)
    assert sum(summary["outcomes"].values()) == summary["rows"] == 4
    decided_rows = [r for r in out if r.outcome == "decided"]
    hits = sum(r.desk == r.truth for r in decided_rows) / len(decided_rows)
    assert summary["desk_alone"]["on_its_decided_rows"]["exact_10"]["value"] == hits
    assert summary["floor_on_all_rows"]["rows"] == 4
    routed = summary["desk_proposals_routed_to_a_person"]
    assert routed["rows"] == summary["outcomes"]["to a person"]


def test_an_empty_outcome_is_reported_as_no_rows() -> None:
    assert fvd.summarize([fvd.Row("a", "7323930060", "7323930060", "decided", "7323930060", None)])[
        "floor_by_desk_outcome"
    ]["asked"] == {"rows": 0}
