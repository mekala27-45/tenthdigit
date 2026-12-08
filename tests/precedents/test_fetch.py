"""The dataset fetch reads the file list from the tree, keeps a lock, and resumes."""

from __future__ import annotations

import json
from pathlib import Path

from tenthdigit_core.lock import Lock
from tenthdigit_precedents import fetch

TREES = {
    fetch.tree_url("flexifyai/cross_rulings_hts_dataset_for_tariffs"): [
        {"type": "file", "path": "README.md"},
        {"type": "file", "path": ".gitattributes"},
        {"type": "directory", "path": "data"},
        {"type": "file", "path": "data/train.jsonl"},
        {"type": "file", "path": "data/test.jsonl"},
    ],
    fetch.tree_url("ATH-MaaS/HSCodeComp"): [{"type": "file", "path": "test.parquet"}],
}


class FakeHub:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def __call__(self, url: str) -> bytes:
        self.calls.append(url)
        if url in TREES:
            return json.dumps(TREES[url]).encode()
        return f"content of {url}".encode()


def test_data_files_keep_data_and_the_card_and_drop_the_rest() -> None:
    tree = json.dumps(TREES[fetch.tree_url("flexifyai/cross_rulings_hts_dataset_for_tariffs")]).encode()
    assert fetch.data_files(tree) == ["README.md", "data/test.jsonl", "data/train.jsonl"]


def test_a_second_fetch_downloads_nothing_already_locked(tmp_path: Path) -> None:
    lock, _ = fetch.fetch(FakeHub(), tmp_path, Lock(source=fetch.SOURCE, release_tag=fetch.RELEASE_TAG))
    assert len(lock.entries) == 4
    assert {e.meta["dataset"] for e in lock.entries} == {"atlas", "hscodecomp"}
    hub = FakeHub()
    lock2, _ = fetch.fetch(hub, tmp_path, lock)
    assert lock2 == lock
    assert all("/tree/" in url for url in hub.calls)


def test_a_changed_file_on_disk_is_fetched_again(tmp_path: Path) -> None:
    lock, _ = fetch.fetch(FakeHub(), tmp_path, Lock(source=fetch.SOURCE, release_tag=fetch.RELEASE_TAG))
    (tmp_path / "atlas__data__train.jsonl").write_text("edited by hand")
    hub = FakeHub()
    fetch.fetch(hub, tmp_path, lock)
    assert any(url.endswith("data/train.jsonl") for url in hub.calls)


class RefusingHub(FakeHub):
    def __call__(self, url: str) -> bytes:
        if "/tree/" in url:
            raise RuntimeError("401 Unauthorized")
        return super().__call__(url)


def test_a_refused_tree_falls_back_to_recorded_paths_or_says_nothing_was_fetched(tmp_path: Path) -> None:
    hub = RefusingHub()
    lock, log = fetch.fetch(hub, tmp_path, Lock(source=fetch.SOURCE, release_tag=fetch.RELEASE_TAG))
    assert {e.meta["path"] for e in lock.entries} == {"README.md", "data/test_data.jsonl"}
    assert any("atlas" in line and "not fetched" in line for line in log)
    assert any("hscodecomp" in line and "recorded file paths" in line for line in log)
