"""Run a tool server over stdio.

python -m tenthdigit_tools.stdio schedule
python -m tenthdigit_tools.stdio precedents
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from tenthdigit_schedule.store import Store

from tenthdigit_tools.servers import build_precedents_server, build_schedule_server, load_precedents

ROOT = Path(__file__).resolve().parents[4]


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "schedule"
    if which == "schedule":
        folder = Path(os.environ.get("TENTHDIGIT_SCHEDULE_STORE", str(ROOT / "data" / "stores" / "schedule")))
        build_schedule_server(Store(folder)).run("stdio")
    elif which == "precedents":
        folder = Path(os.environ.get("TENTHDIGIT_PRECEDENTS", str(ROOT / "data" / "stores" / "precedents")))
        build_precedents_server(load_precedents(folder)).run("stdio")
    else:
        raise SystemExit("name a server: schedule or precedents")


if __name__ == "__main__":
    main()
