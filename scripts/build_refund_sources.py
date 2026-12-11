"""Check every primary refund rule quote against the CBP pages and write rules/refunds/sources.json.

Needs the refunds fetch (the pages and their lock). CI pulls both from the data-refunds release and
runs this with --check, which fails when the committed sources.json is not what the pages say.

python scripts/build_refund_sources.py --pages data/raw/refunds [--check]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tenthdigit_core.lock import Lock
from tenthdigit_refunds import rules, sources

RULES = ROOT / "rules" / "refunds"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pages", type=Path, required=True)
    parser.add_argument("--lock", type=Path, default=None)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    lock_path = args.lock or args.pages / "refunds.lock.json"
    lock = Lock.model_validate_json(lock_path.read_text(encoding="utf-8"))
    pages = sources.read_pages(args.pages, lock)
    built = rules.build(rules.read_rules(RULES / "rules.yaml"), pages)
    path = RULES / "sources.json"
    if args.check:
        held = rules.Sources.model_validate_json(path.read_text(encoding="utf-8")) if path.exists() else None
        if held != built:
            print("rules/refunds/sources.json differs from what the CBP pages say")
            return 1
    else:
        rules.write_sources(built, path)
    print(f"{len(built.found)} quotes found on {len(built.pages)} CBP pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
