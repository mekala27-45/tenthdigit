"""Build the schedule store from the fetched releases in data/raw/schedule.

Every release in the lock is read, checked against its digest, and versioned in order. The store is
written to data/stores/schedule with a store.json of digests, and a summary goes to
results/schedule/store.json.

python scripts/build_store.py
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

import pyarrow.compute as pc
from tenthdigit_core import lock as locks
from tenthdigit_schedule import fetch, store

RAW = ROOT / "data" / "raw" / "schedule"
OUT = ROOT / "data" / "stores" / "schedule"


def main() -> int:
    lock = locks.load(
        ROOT / "data" / "locks" / "schedule.lock.json", source=fetch.SOURCE, release_tag=fetch.RELEASE_TAG
    )
    if not lock.entries:
        raise SystemExit("the schedule lock is empty; run the fetch-data workflow first")
    bad = [e.name for e in lock.entries if not locks.verify(e, RAW)]
    if bad:
        raise SystemExit(f"files on disk do not match the lock: {bad[:5]}")
    inputs = []
    for entry in lock.entries:
        release = fetch.Release(
            name=entry.name,
            title=entry.meta["title"],
            start=date.fromisoformat(entry.meta["start"]),
            end=date.fromisoformat(entry.meta["end"]) if entry.meta["end"] else None,
        )
        inputs.append((release, fetch.read_release(RAW, entry.name), entry.sha256))
    versions, releases, quarantine = store.build(inputs)
    digests = store.write(OUT, versions, releases, quarantine)
    unreconciled = releases.filter(pc.invert(releases["reconciled"])).num_rows
    by_digest: dict[str, list[str]] = {}
    for entry in lock.entries:
        by_digest.setdefault(entry.sha256, []).append(entry.name)
    identical = sorted(sorted(names) for names in by_digest.values() if len(names) > 1)
    summary = {
        "releases": releases.num_rows,
        "first_release": releases["release"][0].as_py(),
        "last_release": releases["release"][-1].as_py(),
        "line_versions": versions.num_rows,
        "distinct_codes": len(set(versions["code"].to_pylist())),
        "quarantined_rows": quarantine.num_rows,
        "unreconciled_releases": unreconciled,
        "identical_source_files": identical,
        "digests": digests,
    }
    target = ROOT / "results" / "schedule" / "store.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 1 if unreconciled else 0


if __name__ == "__main__":
    sys.exit(main())
