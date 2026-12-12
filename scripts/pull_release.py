"""Download the files a fetch workflow stored in a GitHub release, and check them against the lock.

The lock comes from the release too. A file already on disk with the digest the lock names is not
downloaded again.

python scripts/pull_release.py schedule
python scripts/pull_release.py datasets
python scripts/pull_release.py watch      # the Federal Register notices the watch replay reads
python scripts/pull_release.py store      # the built schedule store, checked against store.json
python scripts/pull_release.py census     # the study's Census tables, from the data-study release
python scripts/pull_release.py cassettes --run ID  # one recording run's cassettes, checked, from evidence
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

import httpx
from tenthdigit_core import lock as locks

REPO = "mekala27-45/tenthdigit"
API = "https://api.github.com"


def client() -> httpx.Client:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "tenthdigit"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return httpx.Client(headers=headers, timeout=180.0, follow_redirects=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", choices=["schedule", "datasets", "store", "watch", "census", "cassettes"])
    parser.add_argument("--run", help="the record-cassettes workflow run whose recording to add")
    args = parser.parse_args()
    if args.source == "store":
        return pull_store()
    if args.source == "cassettes":
        if not args.run or not args.run.isdigit():
            raise SystemExit("name the recording run: --run followed by its number")
        return pull_cassettes(args.run)
    tag = "data-study" if args.source == "census" else f"data-{args.source}"
    folder = ROOT / "data" / "raw" / args.source
    folder.mkdir(parents=True, exist_ok=True)
    lock_path = ROOT / "data" / "locks" / f"{args.source}.lock.json"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with client() as http:
        release = http.get(f"{API}/repos/{REPO}/releases/tags/{tag}")
        release.raise_for_status()
        assets = {a["name"]: a for a in release.json()["assets"]}
        if f"{args.source}.lock.json" not in assets:
            raise SystemExit(f"the release {tag} holds no lock yet; the fetch has not finished")

        def download(name: str, target: Path) -> None:
            response = http.get(assets[name]["url"], headers={"Accept": "application/octet-stream"})
            response.raise_for_status()
            target.write_bytes(response.content)

        download(f"{args.source}.lock.json", lock_path)
        lock = locks.Lock.model_validate_json(lock_path.read_text(encoding="utf-8"))
        fetched = 0
        for entry in lock.entries:
            if locks.verify(entry, folder):
                continue
            if entry.stored_as not in assets:
                raise SystemExit(f"{entry.stored_as} is in the lock but not in the release")
            download(entry.stored_as, folder / entry.stored_as)
            if not locks.verify(entry, folder):
                raise SystemExit(f"{entry.stored_as} does not match the digest in the lock")
            fetched += 1
    print(f"{tag}: {len(lock.entries)} files in the lock, {fetched} downloaded, all match their digests")
    return 0


def pull_cassettes(run: str) -> int:
    """One recording run's packed cassettes from the evidence release. Every file is checked before
    any is added to evals/cassettes."""
    import tempfile

    from scripts import record_cassettes

    name = f"cassettes-{run}.tar.gz"
    with client() as http:
        release = http.get(f"{API}/repos/{REPO}/releases/tags/evidence")
        release.raise_for_status()
        assets = {a["name"]: a for a in release.json()["assets"]}
        if name not in assets:
            raise SystemExit(f"the evidence release holds no {name}; that run recorded nothing")
        response = http.get(assets[name]["url"], headers={"Accept": "application/octet-stream"})
        response.raise_for_status()
    with tempfile.TemporaryDirectory() as tmp:
        packed = Path(tmp) / name
        packed.write_bytes(response.content)
        added = record_cassettes.unpack(packed)
    print(f"{name}: {len(added)} cassettes added to evals/cassettes, every one checked")
    return 0


def pull_store() -> int:
    """The built store, by its plain release download addresses, so no API call is needed and an
    unauthenticated build is not rate limited. Every file is checked against store.json."""
    import json

    from tenthdigit_core.hashing import sha256_file

    folder = ROOT / "data" / "stores" / "schedule"
    folder.mkdir(parents=True, exist_ok=True)
    base = f"https://github.com/{REPO}/releases/download/store-schedule"
    with httpx.Client(timeout=180.0, follow_redirects=True, headers={"User-Agent": "tenthdigit"}) as http:

        def download(name: str) -> None:
            response = http.get(f"{base}/{name}")
            response.raise_for_status()
            (folder / name).write_bytes(response.content)

        download("store.json")
        digests = json.loads((folder / "store.json").read_text(encoding="utf-8"))
        for name, digest in digests.items():
            path = folder / f"{name}.parquet"
            if not (path.exists() and sha256_file(path) == digest):
                download(f"{name}.parquet")
            if sha256_file(path) != digest:
                raise SystemExit(f"{path.name} does not match the digest in store.json")
    print(f"store-schedule: {len(digests)} files, all match store.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
