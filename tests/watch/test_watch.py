"""The watch: notices are ranked by rules, the Federal Register searches stay bounded, notes need a
citation, new releases are found in the live list, and a brief names the line and the dollars.

Every notice, product and release here is synthetic and made up for the tests. The schedule is the
small synthetic one the duty tests use."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from tenthdigit_schedule.store import Store
from tenthdigit_sim.model import Product
from tenthdigit_watch import federal_register, notes, pipeline, scout
from tenthdigit_watch.model import Notice

from tests.duty.schedule import CHANGE, built

ROOT = Path(__file__).resolve().parents[2]


def notice(
    number: str, title: str, *, day: str = "2025-05-20", kind: str = "Notice", agency: str = ""
) -> Notice:
    return Notice(
        document_number=number,
        title=title,
        type=kind,
        publication_date=date.fromisoformat(day),
        agencies=(agency,) if agency else (),
        html_url=f"https://www.federalregister.gov/documents/{number}",
    )


def product(pid: str, code: str, origin: str = "Westmark") -> Product:
    return Product(
        id=pid,
        family="synthetic",
        code=code,
        name=f"Synthetic item {pid}",
        description="synthetic",
        supplier="Synthetic supplier",
        origin=origin,
        unit_price=Decimal("10.00"),
        yearly_units=100,
    )


@pytest.fixture(scope="module")
def schedule(tmp_path_factory: pytest.TempPathFactory) -> Store:
    return built(tmp_path_factory.mktemp("watch"))


def test_a_notice_naming_a_catalog_heading_ranks_above_one_that_does_not() -> None:
    near = notice(
        "2025-00001", "Modifications to the Harmonized Tariff Schedule for heading 6911 and 9903.88.15"
    )
    far = notice("2025-00002", "Fisheries quota for the Westmark season")
    r = scout.rank(near, ["6911"])
    assert r.score >= scout.THRESHOLD and "6911" in r.headings and "9903.88.15" in r.measures
    assert scout.rank(far, ["6911"]).score < scout.THRESHOLD


def test_a_presidential_document_from_a_watched_agency_is_relevant_without_a_heading() -> None:
    n = notice(
        "2025-00003",
        "Adjusting imports",
        kind="Presidential Document",
        agency="executive-office-of-the-president",
    )
    assert scout.rank(n, ["6911"]).score == 2


def test_relevance_keeps_only_the_window() -> None:
    inside = notice("2025-00004", "Harmonized Tariff Schedule, chapter 69", day="2025-05-31")
    outside = notice("2025-00005", "Harmonized Tariff Schedule, chapter 69", day="2025-01-01")
    got = scout.relevant([inside, outside], ["6911"], date(2025, 1, 1), date(2025, 6, 1))
    assert [r.notice.document_number for r in got] == ["2025-00004"]


def test_new_releases_are_those_the_store_does_not_hold_since_its_first_day() -> None:
    live = [
        {"name": "2025HTSRev2", "releaseStartDate": "07/01/2025"},
        {"name": "2025HTSRev1", "releaseStartDate": "06/01/2025"},
        {"name": "2019HTSBasic", "releaseStartDate": "01/01/2019"},
        {"name": "2025HTSBasic", "releaseStartDate": "01/01/2025"},
    ]
    assert scout.new_releases(live, ["2025HTSBasic", "2025HTSRev1"], date(2025, 1, 1)) == ["2025HTSRev2"]


def test_a_federal_register_search_is_bounded() -> None:
    with pytest.raises(ValueError):
        federal_register.url("anything", date(2025, 1, 1), date(2025, 2, 1))
    with pytest.raises(ValueError):
        federal_register.url("hts", date(2025, 2, 1), date(2025, 1, 1))
    u = federal_register.url("hts", date(2025, 1, 1), date(2025, 2, 1))
    assert u.startswith(federal_register.API) and "per_page=200" in u


def test_collect_follows_only_the_api_and_stops_at_the_page_limit() -> None:
    calls: list[str] = []

    def get(url: str) -> bytes:
        calls.append(url)
        n = len(calls)
        return json.dumps(
            {
                "count": 25,
                "results": [{"document_number": f"2025-{n:05d}"}],
                "next_page_url": f"https://www.federalregister.gov/api/v1/documents?page={n + 1}",
            }
        ).encode()

    rows, count = federal_register.collect(get, "hts", date(2025, 1, 1), date(2025, 2, 1))
    assert len(calls) == federal_register.MAX_PAGES and len(rows) == federal_register.MAX_PAGES
    assert count == 25

    def elsewhere(url: str) -> bytes:
        return json.dumps({"results": [], "next_page_url": "https://example.invalid/next"}).encode()

    calls.clear()
    assert federal_register.collect(elsewhere, "hts", date(2025, 1, 1), date(2025, 2, 1)) == ([], 0)


def test_a_note_without_a_citation_does_not_load(tmp_path: Path) -> None:
    bad = tmp_path / "notes.yaml"
    bad.write_text("notes:\n  - {id: a, date: 2025-01-01, kind: court, text: a synthetic ruling note}\n")
    with pytest.raises(ValueError):
        notes.load(bad)
    assert all(n.citation.startswith("https://") for n in notes.load(ROOT / "rules" / "watch" / "notes.yaml"))


def test_a_brief_names_the_changed_line_and_the_dollars(schedule: Store) -> None:
    catalog = [product("P001", "6911.10.10.00"), product("P002", "7323.93.00.80")]
    found = [notice("2025-00006", "Harmonized Tariff Schedule, heading 6911", day="2025-05-30")]
    brief = pipeline.run(schedule, catalog, None, "2025HTSBasic", "2025HTSRev1", found)
    assert not brief.quiet and brief.valid_from == CHANGE
    hit = {i.product: i for i in brief.impacts}
    assert "P001" in hit
    p = hit["P001"]
    assert any(c.display == "6911.10.10" and "general" in c.what for c in p.lines)
    assert p.duty_before is not None and p.duty_after is not None
    if p.yearly_effect is not None:
        assert p.yearly_effect == p.duty_after - p.duty_before
    assert "2025-00006" in p.notices
    assert [h.product for h in brief.handoff] == list(hit)
    assert "never merges" in brief.text and "\u2014" not in brief.text


def test_a_release_that_changes_nothing_for_the_catalog_is_quiet_in_one_line(schedule: Store) -> None:
    brief = pipeline.run(
        schedule, [product("P002", "7323.93.00.80", "Southmark")], None, "2025HTSBasic", "2025HTSRev1"
    )
    assert brief.quiet and brief.text.startswith("Quiet:") and len(brief.text.splitlines()) == 1
    with pytest.raises(ValueError):
        pipeline.run(schedule, [], None, "2025HTSRev1", "2025HTSRev1")


def test_the_watch_has_no_merge() -> None:
    names = {n for m in (pipeline, scout, federal_register, notes) for n in dir(m)}
    assert not any("merge" in n.lower() for n in names)


def test_the_replay_scores_the_watch_against_the_diff(schedule: Store) -> None:
    from scripts import watch_replay

    catalog = [product("P001", "6911.10.10.00"), product("P002", "7323.93.00.80", "Southmark")]
    row = watch_replay.one(schedule, catalog, None, (), (), "2025HTSBasic", "2025HTSRev1")
    truth = watch_replay.truth(schedule, catalog, None, "2025HTSBasic", "2025HTSRev1")
    assert "P001" in truth and row["truth"] == len(truth)
    assert row["both"] <= min(row["truth"], row["found"])
    assert row["missed_count"] == row["truth"] - row["both"]
    assert row["extra_count"] == row["found"] - row["both"]
    assert sum(row["missed_by_change"].values()) == row["missed_count"]
    assert watch_replay.score(0, 0, 0) == (None, None)
    assert watch_replay.score(4, 2, 2) == (1.0, 0.5)
