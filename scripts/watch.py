"""The watch job: say what changed for the catalog since the last release the watch saw.

python scripts/watch.py pending --live-list PATH
    Print the releases in the live list that the store does not hold. In a workflow, also write them
    to the step output as pending.

python scripts/watch.py run [--fetch-notices] [--previous A --release B]
    Brief every release the store holds after the last one in data/watch/state.json, or one pinned
    pair with --previous and --release (a replay, which leaves the state alone). Notices come from
    the Federal Register for the days since the state's last check when --fetch-notices is given, and
    otherwise from the files in data/raw/watch. Each brief goes to results/watch/briefs as JSON and
    as the text of a pull request. On a quiet day it prints one line and writes nothing else.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, timedelta
from itertools import pairwise
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tenthdigit_duty import scope
from tenthdigit_schedule.store import Store
from tenthdigit_sim.model import Product
from tenthdigit_watch import federal_register, notes, pipeline, scout
from tenthdigit_watch.model import Brief, Notice

STORE = ROOT / "data" / "stores" / "schedule"
STATE = ROOT / "data" / "watch" / "state.json"
NOTES = ROOT / "rules" / "watch" / "notes.yaml"
RAW = ROOT / "data" / "raw" / "watch"
OUT = ROOT / "results" / "watch" / "briefs"
SCOPE = ROOT / "rules" / "scope"
CATALOG = ROOT / "data" / "sim" / "catalog.json"


def output(**values: str) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            for k, v in values.items():
                f.write(f"{k}={v}\n")


def live(path: Path | None) -> list[dict[str, Any]]:
    if path is None:
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, list) else []


def pending(args: argparse.Namespace) -> int:
    store = Store(STORE)
    held = store.releases()
    names = scout.new_releases(live(args.live_list), (r["release"] for r in held), held[0]["valid_from"])
    print(" ".join(names) if names else "the store holds every release in the live list")
    output(pending=" ".join(names))
    return 0


def notices_since(start: date, end: date, fetch: bool) -> tuple[Notice, ...]:
    if not fetch:
        return federal_register.read(RAW) if RAW.exists() else ()
    import httpx

    headers = {"User-Agent": "tenthdigit/0.1 (personal research project; github.com/mekala27-45/tenthdigit)"}
    with httpx.Client(headers=headers, timeout=60.0, follow_redirects=True) as client:

        def get(url: str) -> bytes:
            response = client.get(url)
            response.raise_for_status()
            return response.content

        rows = [r for s in federal_register.SEARCHES for r in federal_register.collect(get, s, start, end)[0]]
    return federal_register.notices(rows)


def save(brief: Brief, replay: bool) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    stem = f"{brief.release}{'-replay' if replay else ''}"
    (OUT / f"{stem}.json").write_text(brief.model_dump_json(indent=1) + "\n", encoding="utf-8")
    body = OUT / f"{stem}.md"
    body.write_text(brief.text + "\n", encoding="utf-8")
    return body


def run(args: argparse.Namespace) -> int:
    store = Store(STORE)
    releases = [r["release"] for r in store.releases()]
    state = json.loads(STATE.read_text(encoding="utf-8"))
    replay = bool(args.release)
    if replay:
        pairs = [(args.previous or releases[releases.index(args.release) - 1], args.release)]
    else:
        after = releases[releases.index(state["last_release"]) + 1 :]
        chain = [state["last_release"], *after]
        pairs = list(pairwise(chain))
    today = date.today()
    checked = date.fromisoformat(state["checked"])
    starts = {r["release"]: r["valid_from"] for r in store.releases()}
    start = min([checked, *(starts[a] for a, _ in pairs)])
    found = notices_since(start - timedelta(days=1), today, args.fetch_notices)
    book = scope.load(SCOPE / "country_measures.yaml", SCOPE / "sources.json")
    catalog = [Product.model_validate(p) for p in json.loads(CATALOG.read_text(encoding="utf-8"))]
    recorded = notes.load(NOTES)
    briefs = [pipeline.run(store, catalog, book, a, b, found, recorded) for a, b in pairs]
    loud = [b for b in briefs if not b.quiet]
    # A notice with no new release is raised once: the daily job looks at the day it runs on.
    fresh = (
        scout.relevant(found, pipeline.headings(catalog), today - timedelta(days=1), today)
        if not pairs
        else ()
    )
    if not loud and not fresh:
        newest = pairs[-1][1] if pairs else state["last_release"]
        print(f"Quiet: nothing new for the catalog since {state['checked']}; the newest release is {newest}.")
        output(changed="false")
        if not replay:
            STATE.write_text(
                json.dumps({"last_release": newest, "checked": today.isoformat()}) + "\n", "utf-8"
            )
        return 0
    bodies = [save(b, replay) for b in loud]
    if fresh:
        lines = ["Relevant notices since the last check, with no new release yet:", ""]
        lines += [
            f"- {r.notice.document_number}, {r.notice.publication_date}: {r.notice.title}" for r in fresh
        ]
        path = OUT / f"notices-{today.isoformat()}.md"
        OUT.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        bodies.append(path)
    body = ROOT / "results" / "watch" / "body.md"
    body.write_text("\n\n".join(p.read_text(encoding="utf-8") for p in bodies), encoding="utf-8")
    release = loud[-1].release if loud else f"notices-{today.isoformat()}"
    if not replay:
        newest = pairs[-1][1] if pairs else state["last_release"]
        STATE.write_text(json.dumps({"last_release": newest, "checked": today.isoformat()}) + "\n", "utf-8")
    for b in loud:
        print(b.text.splitlines()[0])
    output(
        changed="true", release=release, replay="true" if replay else "false", pull=str(bool(loud)).lower()
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("pending")
    p.add_argument("--live-list", type=Path, required=True)
    r = sub.add_parser("run")
    r.add_argument("--fetch-notices", action="store_true")
    r.add_argument("--previous", default="")
    r.add_argument("--release", default="")
    args = parser.parse_args()
    return pending(args) if args.command == "pending" else run(args)


if __name__ == "__main__":
    sys.exit(main())
