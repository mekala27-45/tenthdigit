"""Check every scope rule quote against the chapter 99 PDF and write rules/scope/sources.json.

Needs the chapter 99 fetch (the PDF and its lock). CI pulls both from the data-chapter99 release and
runs this with --check, which fails when the committed sources.json is not what the PDF says.

python scripts/build_scope_sources.py --chapter99 data/raw/chapter99 [--check]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tenthdigit_core.lock import Lock
from tenthdigit_duty import scope
from tenthdigit_schedule import chapter99

RULES = ROOT / "rules" / "scope"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--chapter99", type=Path, required=True)
    parser.add_argument("--lock", type=Path, default=None)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    lock_path = args.lock or args.chapter99 / "chapter99.lock.json"
    lock = Lock.model_validate_json(lock_path.read_text(encoding="utf-8"))
    (entry,) = [e for e in lock.entries if e.name == chapter99.DOCUMENTS[0]]
    text = chapter99.read_text(args.chapter99)
    rules = scope.read_rules(RULES / "country_measures.yaml")
    built = scope.build(rules, text, entry.meta["release"], entry.sha256)
    path = RULES / "sources.json"
    if args.check:
        held = scope.Sources.model_validate_json(path.read_text(encoding="utf-8")) if path.exists() else None
        if held != built:
            print("rules/scope/sources.json differs from what the chapter 99 PDF says")
            return 1
    else:
        scope.write_sources(built, path)
    print(f"{len(built.quotes)} quotes found in {entry.meta['release']} chapter 99")
    return 0


if __name__ == "__main__":
    sys.exit(main())
