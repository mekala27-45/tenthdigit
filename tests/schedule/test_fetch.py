"""The schedule fetch reads file names from the archive page, keeps a lock, and resumes."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from tenthdigit_core.lock import Lock
from tenthdigit_schedule import fetch

RELEASES = [
    {
        "name": "2026HTSRev2",
        "title": "Revision 2 (2026)",
        "creator": "a staff member",
        "releaseStartDate": "02/01/2026",
        "releaseEndDate": None,
    },
    {
        "name": "2026HTSRev1",
        "title": "Revision 1 (2026)",
        "creator": "a staff member",
        "releaseStartDate": "01/10/2026",
        "releaseEndDate": "02/01/2026",
    },
    {
        "name": "2023HTSRev9",
        "title": "Revision 9 (2023)",
        "creator": "a staff member",
        "releaseStartDate": "11/01/2023",
        "releaseEndDate": "01/10/2026",
    },
    {
        "name": "2022HTSRev3",
        "title": "Revision 3 (2022)",
        "releaseStartDate": "03/01/2022",
        "releaseEndDate": "11/01/2023",
    },
]

PAGE = """
<tr><td><a href="https://hts.usitc.gov/download?release=2026HTSRev2&amp;releaseDate=01%2F30%2F2026">x</a></td>
<td><a href="/sites/default/files/tata/hts/hts_2026_revision_2_csv.csv">csv</a>
<a href="/sites/default/files/tata/hts/hts_2026_revision_2_json.json">json</a></td></tr>
<tr><td><a href="https://hts.usitc.gov/download?release=2026HTSRev1&amp;releaseDate=01%2F09%2F2026">x</a></td>
<td><a href="/sites/default/files/tata/hts/hts_2026_revision_1_json.json">json</a></td></tr>
<tr><td><a href="https://hts.usitc.gov/view/release?release=2023HTSRev9">HTML</a></td>
<td><a href="/sites/default/files/tata/hts/hts_2023_revision_9_json.json">json</a></td></tr>
"""

ROWS = [{"htsno": "9403.60.80", "indent": "1", "description": "Other wooden furniture", "general": "Free"}]


class FakeServer:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def __call__(self, url: str) -> bytes:
        self.calls.append(url)
        if url == fetch.RELEASE_LIST_URL:
            return json.dumps(RELEASES).encode()
        if url == fetch.ARCHIVE_URL:
            return PAGE.encode()
        if url.startswith(fetch.ARCHIVE_URL + "?page="):
            return b"<html>no rows</html>"
        if url.endswith("_json.json"):
            return json.dumps(ROWS).encode()
        raise AssertionError(f"unexpected address {url}")


def test_archive_links_pair_each_json_file_with_the_release_in_its_row() -> None:
    links = fetch.archive_links(PAGE)
    assert links["2026HTSRev2"].endswith("hts_2026_revision_2_json.json")
    assert links["2026HTSRev1"].endswith("hts_2026_revision_1_json.json")
    assert links["2026HTSRev2"].startswith("https://www.usitc.gov/")


def test_a_row_that_names_its_release_with_a_view_address_is_paired_too() -> None:
    assert fetch.archive_links(PAGE)["2023HTSRev9"].endswith("hts_2023_revision_9_json.json")


def test_releases_since_keep_a_release_still_in_force_on_the_first_day() -> None:
    kept = fetch.releases_since(fetch.parse_release_list(json.dumps(RELEASES).encode()))
    assert [r.name for r in kept] == ["2023HTSRev9", "2026HTSRev1", "2026HTSRev2"]
    assert kept[-1].end is None and kept[0].start == date(2023, 11, 1)


def test_the_release_list_is_stored_without_staff_names(tmp_path: Path) -> None:
    fetch.fetch(FakeServer(), tmp_path, Lock(source=fetch.SOURCE, release_tag=fetch.RELEASE_TAG))
    stored = json.loads((tmp_path / "releaseList.json").read_text())
    assert all("creator" not in item for item in stored)


def test_a_first_run_fetches_and_locks_every_release_and_a_second_fetches_nothing(tmp_path: Path) -> None:
    server = FakeServer()
    lock, _ = fetch.fetch(server, tmp_path, Lock(source=fetch.SOURCE, release_tag=fetch.RELEASE_TAG))
    assert [e.name for e in lock.entries] == ["2023HTSRev9", "2026HTSRev1", "2026HTSRev2"]
    assert all(e.meta["rows"] == "1" for e in lock.entries)
    assert fetch.read_release(tmp_path, "2026HTSRev2") == ROWS
    again = FakeServer()
    lock2, log2 = fetch.fetch(again, tmp_path, lock)
    assert lock2 == lock
    assert not any(url.endswith("_json.json") for url in again.calls)
    assert "nothing to fetch" in log2[-1]


def test_a_file_left_by_a_stopped_run_is_recovered_without_fetching_it_again(tmp_path: Path) -> None:
    server = FakeServer()
    lock, _ = fetch.fetch(server, tmp_path, Lock(source=fetch.SOURCE, release_tag=fetch.RELEASE_TAG))
    empty = Lock(source=fetch.SOURCE, release_tag=fetch.RELEASE_TAG)
    again = FakeServer()
    lock2, log = fetch.fetch(again, tmp_path, empty)
    assert {e.name for e in lock2.entries} == {e.name for e in lock.entries}
    assert not any(url.endswith("_json.json") for url in again.calls)
    assert any("recovered" in line for line in log)


def test_a_limit_fetches_only_that_many_new_releases(tmp_path: Path) -> None:
    lock, _ = fetch.fetch(
        FakeServer(), tmp_path, Lock(source=fetch.SOURCE, release_tag=fetch.RELEASE_TAG), limit=1
    )
    assert [e.name for e in lock.entries] == ["2023HTSRev9"]
