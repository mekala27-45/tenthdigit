"""Fetch the public precedent datasets from Hugging Face.

Two datasets, both on the closed source list in docs/SPEC.md section 6:

- ATLAS, flexifyai/cross_rulings_hts_dataset_for_tariffs, MIT: product descriptions with a code and
  reasoning, drawn from customs rulings.
- HSCodeComp, ATH-MaaS/HSCodeComp (first published as AIDC-AI/HSCodeComp, renamed), Apache 2.0:
  products labeled by experts, used only as a transfer test and never trained on.

The file list is read from the dataset tree. The tree API refuses anonymous calls from a runner, so
when it does, the fetch falls back to file paths read by a person from the dataset's file page and
recorded here with the date read, and tries a plain download of each. A read token is sent only
when HF_TOKEN is set.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from tenthdigit_core.hashing import sha256_bytes, sha256_file
from tenthdigit_core.lock import Lock, LockEntry, now_utc, verify

SOURCE = "huggingface-datasets"
RELEASE_TAG = "data-datasets"
DATA_SUFFIXES = (".parquet", ".jsonl", ".json", ".csv")


@dataclass(frozen=True)
class Dataset:
    key: str
    repo: str
    licence: str
    role: str
    known_files: tuple[str, ...] = ()


DATASETS = (
    Dataset(
        "atlas", "flexifyai/cross_rulings_hts_dataset_for_tariffs", "MIT", "tracks A and the precedent index"
    ),
    # File paths read from the dataset card and file page on 2026-12-08.
    Dataset(
        "hscodecomp",
        "ATH-MaaS/HSCodeComp",
        "Apache-2.0",
        "track B transfer test, never trained on",
        known_files=("README.md", "data/test_data.jsonl"),
    ),
)

Getter = Callable[[str], bytes]


def tree_url(repo: str) -> str:
    return f"https://huggingface.co/api/datasets/{repo}/tree/main?recursive=true"


def file_url(repo: str, path: str) -> str:
    return f"https://huggingface.co/datasets/{repo}/resolve/main/{path}"


def data_files(tree: bytes) -> list[str]:
    items = json.loads(tree)
    paths = [str(i["path"]) for i in items if i.get("type") == "file"]
    keep = [p for p in paths if p.lower().endswith(DATA_SUFFIXES) or p.lower() == "readme.md"]
    return sorted(keep)


def stored_name(dataset: Dataset, path: str) -> str:
    return f"{dataset.key}__{path.replace('/', '__')}"


def fetch(get: Getter, folder: Path, lock: Lock) -> tuple[Lock, list[str]]:
    log: list[str] = []
    folder.mkdir(parents=True, exist_ok=True)
    held = lock.by_name()
    for dataset in DATASETS:
        try:
            files = data_files(get(tree_url(dataset.repo)))
            log.append(f"{dataset.key}: {len(files)} files in the dataset tree")
        except Exception as err:
            if not dataset.known_files:
                log.append(
                    f"{dataset.key}: the tree was refused ({err}) and no file paths are recorded; not fetched"
                )
                continue
            files = list(dataset.known_files)
            log.append(f"{dataset.key}: the tree was refused, trying {len(files)} recorded file paths")
        for path in files:
            name = stored_name(dataset, path)
            if name in held and verify(held[name], folder):
                log.append(f"{name}: on disk with the digest in the lock")
                continue
            url = file_url(dataset.repo, path)
            raw = get(url)
            target = folder / name
            target.write_bytes(raw)
            entry = LockEntry(
                name=name,
                source_url=url,
                size=len(raw),
                sha256=sha256_bytes(raw),
                fetched_at=now_utc(),
                stored_as=name,
                stored_size=target.stat().st_size,
                stored_sha256=sha256_file(target),
                meta={"dataset": dataset.key, "repo": dataset.repo, "licence": dataset.licence, "path": path},
            )
            lock = lock.with_entry(entry)
            log.append(f"{name}: {entry.size} bytes, sha256 {entry.sha256[:12]}")
    return lock, log
