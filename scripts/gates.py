"""Run every gate in order and stop at the first that fails.

python scripts/gates.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from scripts import (
    check_no_em_dash,
    check_page_numbers,
    check_published_numbers,
    check_secrets,
    check_statement,
    check_vocabulary,
    scan_for_planted_identifiers,
)


def main() -> int:
    steps = [
        ("secret scan", lambda: check_secrets.check(ROOT)),
        ("dash gate", lambda: check_no_em_dash.check(ROOT)),
        ("vocabulary gate", lambda: check_vocabulary.check(ROOT)),
        ("statement gate", lambda: check_statement.check(ROOT)),
        ("identifier scan", lambda: scan_for_planted_identifiers.check(ROOT)),
        ("claim gate", lambda: check_published_numbers.check(ROOT)),
        ("page number gate", lambda: check_page_numbers.check(ROOT)),
    ]
    for name, run in steps:
        try:
            count = run()
        except (ValueError, AssertionError) as err:
            print(f"{name} failed: {err}", file=sys.stderr)
            return 1
        print(f"{name}: passed on {count} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
