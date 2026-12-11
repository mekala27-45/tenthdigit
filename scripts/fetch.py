"""Fetch a source into data/raw and write its lock to data/locks.

Run by the fetch-data workflow, which holds any token and uploads each file to a GitHub release as
soon as it is stored, so a stopped run resumes where it stopped.

python scripts/fetch.py schedule [--limit N]
python scripts/fetch.py datasets
python scripts/fetch.py notes
python scripts/fetch.py chapter99
python scripts/fetch.py refunds
python scripts/fetch.py watch
python scripts/fetch.py census [--limit N]   (needs CENSUS_API_KEY)
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

import httpx
from tenthdigit_core import lock as locks

USER_AGENT = "tenthdigit/0.1 (personal research project; github.com/mekala27-45/tenthdigit)"


def getter(token: str | None = None) -> httpx.Client:
    headers = {"User-Agent": USER_AGENT}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return httpx.Client(headers=headers, timeout=180.0, follow_redirects=True)


def uploader(tag: str | None) -> Callable[[Path], None] | None:
    if not tag:
        return None

    def upload(path: Path) -> None:
        subprocess.run(["gh", "release", "upload", tag, str(path), "--clobber"], check=True)

    return upload


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "source", choices=["schedule", "datasets", "notes", "chapter99", "refunds", "watch", "census"]
    )
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    if args.source == "schedule":
        from tenthdigit_schedule import fetch as source
    elif args.source == "notes":
        from tenthdigit_schedule import notes as source  # type: ignore[no-redef]
    elif args.source == "chapter99":
        from tenthdigit_schedule import chapter99 as source  # type: ignore[no-redef]
    elif args.source == "refunds":
        from tenthdigit_refunds import sources as source  # type: ignore[no-redef]
    elif args.source == "watch":
        from tenthdigit_watch import federal_register as source  # type: ignore[no-redef]
    elif args.source == "census":
        return census(args.limit)
    else:
        from tenthdigit_precedents import fetch as source  # type: ignore[no-redef]
    folder = ROOT / "data" / "raw" / args.source
    lock_path = ROOT / "data" / "locks" / f"{args.source}.lock.json"
    lock = locks.load(lock_path, source=source.SOURCE, release_tag=source.RELEASE_TAG)
    token = os.environ.get("HF_TOKEN") if args.source == "datasets" else None
    with getter(token) as client:

        def get(url: str) -> bytes:
            response = client.get(url)
            response.raise_for_status()
            return response.content

        if args.source == "schedule":
            upload = uploader(os.environ.get("TENTHDIGIT_RELEASE_TAG"))
            new_lock, log = source.fetch(get, folder, lock, on_stored=upload, limit=args.limit)  # type: ignore[call-arg]
        else:
            new_lock, log = source.fetch(get, folder, lock)
    locks.save(new_lock, lock_path)
    for line in log:
        print(line)
    summary = {
        "source": args.source,
        "entries": len(new_lock.entries),
        "bytes": sum(e.size for e in new_lock.entries),
        "log": log,
    }
    evidence = ROOT / "results" / "fetch" / f"{args.source}.json"
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    return 0


def census(limit: int | None) -> int:
    """The study's trade statistics. The key is added to each request here and nowhere else, and an
    error names the address without it."""
    from tenthdigit_study import census as source

    folder = ROOT / "data" / "raw" / "census"
    lock_path = ROOT / "data" / "locks" / "census.lock.json"
    lock = locks.load(lock_path, source=source.SOURCE, release_tag=source.RELEASE_TAG)
    key = os.environ.get("CENSUS_API_KEY", "")
    with getter() as client:

        def get(url: str) -> bytes:
            sent = url if not key or url == source.VARIABLES else f"{url}&{urlencode({'key': key})}"
            response = client.get(sent)
            if response.is_error:
                raise SystemExit(f"census answered {response.status_code} for {url}")
            return response.content

        upload = uploader(os.environ.get("TENTHDIGIT_RELEASE_TAG"))
        codes = source.lines(ROOT / "data" / "study" / "lines.json")
        new_lock, log = source.fetch(get, folder, lock, codes, on_stored=upload, limit=limit if key else 0)
    if not key:
        for line in log:
            print(line)
        raise SystemExit("CENSUS_API_KEY is not set: the variable list was checked, and no line was fetched")
    locks.save(new_lock, lock_path)
    for line in log:
        print(line)
    summary = {
        "source": "census",
        "entries": len(new_lock.entries),
        "lines": len(codes),
        "bytes": sum(e.size for e in new_lock.entries),
        "log": log,
    }
    evidence = ROOT / "results" / "fetch" / "census.json"
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
