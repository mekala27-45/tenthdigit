"""Ground every runtime skill in the schedule text and write skills/<name>/sources.json.

Needs the notes fetch (the chapter PDFs) and the schedule JSON of the same release. CI pulls both
from their releases and runs this with --check, which fails when a committed sources.json is not
what the sources say.

python scripts/build_skill_sources.py --notes data/raw/notes --schedule data/raw/schedule [--check]
"""

from __future__ import annotations

import argparse
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tenthdigit_core.lock import Lock
from tenthdigit_schedule import notes
from tenthdigit_skills import evals, ground, parse

SKILLS = ROOT / "skills"
EVALS = ROOT / "evals" / "skills"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--notes", type=Path, required=True)
    parser.add_argument("--schedule", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    lock = Lock.model_validate_json((args.notes / "notes.lock.json").read_text(encoding="utf-8"))
    releases = {e.meta["release"] for e in lock.entries}
    if len(releases) != 1:
        raise SystemExit(f"the notes lock holds more than one release: {sorted(releases)}")
    release = releases.pop()
    rows = json.loads(gzip.decompress((args.schedule / f"{release}.json.gz").read_bytes()))
    schedule = ground.Schedule(rows)
    texts = {e.name: notes.read_text(args.notes, e.name) for e in lock.entries}
    digests = {e.name: e.sha256 for e in lock.entries}
    stale: list[str] = []
    for skill in parse.read_all(SKILLS):
        case_file = EVALS / f"{skill.name}.yaml"
        extra = evals.codes_of(evals.read(case_file)) if case_file.exists() else []
        built = ground.build(skill, texts, digests, schedule, release, extra)
        path = skill.path.parent / "sources.json"
        if args.check:
            if not path.exists() or ground.read(path) != built:
                stale.append(skill.name)
        else:
            ground.write(built, path)
        print(f"{skill.name}: {len(built.quotes)} quotes and {len(built.lines)} lines grounded in {release}")
    if stale:
        print("sources.json differs from the sources for: " + ", ".join(stale))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
