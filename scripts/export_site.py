"""Write the data the web app renders: web/public/data/manifest.json, hero.json and refunds.json.

The manifest is copied as built. The hero is one real line from the schedule store, in force on the
newest release's start date, with its levels and its quoted path, so the first thing the home page
shows is the schedule itself and not a figure typed into a page. The refunds page reads the refund
desk run as scripts/refund_desk.py wrote it, with the upload file reduced to its name, header and row
count.

python scripts/export_site.py
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tenthdigit_schedule.store import Store

HERO_CODE = "9403608040"
OUT = ROOT / "web" / "public" / "data"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "results" / "manifest.json", OUT / "manifest.json")
    store = Store(ROOT / "data" / "stores" / "schedule")
    newest = store.releases()[-1]
    line = store.line_as_of(HERO_CODE, newest["valid_from"])
    if line is None:
        raise SystemExit(f"{HERO_CODE} is not in force in {newest['release']}; choose another hero line")
    levels = []
    for length, name in ((4, "Heading"), (6, "Subheading"), (8, "Tariff line"), (10, "Statistical suffix")):
        row = store.line_as_of(HERO_CODE[:length], newest["valid_from"])
        levels.append(
            {
                "digits": HERO_CODE[length - (4 if length == 4 else 2) : length],
                "name": name,
                "text": row["description"] if row else None,
                "rate": row["general"] if row else "",
            }
        )
    hero = {
        "code": line["display"],
        "release": newest["release"],
        "valid_from": str(newest["valid_from"]),
        "path": json.loads(line["path"]),
        "levels": levels,
        "history_versions": len(store.history(HERO_CODE)),
    }
    (OUT / "hero.json").write_text(json.dumps(hero, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(hero, indent=1, ensure_ascii=False))
    refunds(ROOT / "results" / "refunds")
    watch(ROOT / "results" / "watch")
    return 0


def refunds(folder: Path) -> None:
    desk = json.loads((folder / "desk.json").read_text("utf-8"))
    files = []
    for name in desk["files"]:
        lines = (folder / "simulated-files" / name).read_text("utf-8").splitlines()
        files.append({"name": name, "header": lines[0], "rows": len(lines) - 1})
    desk["files"] = files
    (OUT / "refunds.json").write_text(json.dumps(desk, indent=1) + "\n", encoding="utf-8")


def watch(folder: Path) -> None:
    """The replay scores and each stored brief, cut to what the page shows."""
    replay = json.loads((folder / "replay.json").read_text("utf-8"))
    briefs = []
    for path in sorted((folder / "briefs").glob("*.json")):
        b = json.loads(path.read_text("utf-8"))
        measures: dict[str, int] = {}
        for i in b["impacts"]:
            for m in i["measures"]:
                key = f"{m['line']}: {m['change']}, {m['before_status'] or 'absent'} before and "
                key += f"{m['after_status'] or 'absent'} after"
                measures[key] = measures.get(key, 0) + 1
        briefs.append(
            {
                "name": path.stem,
                "release": b["release"],
                "previous": b["previous"],
                "valid_from": b["valid_from"],
                "lines_changed": b["lines_changed"],
                "chapter99_changed": b["chapter99_changed"],
                "catalog_lines_changed": b["catalog_lines_changed"],
                "products": len(b["impacts"]),
                "not_priced": b["not_priced"],
                "yearly_effect": b["yearly_effect"],
                "measures": [{"text": k, "products": n} for k, n in sorted(measures.items())],
                "notices": [
                    {
                        "number": r["notice"]["document_number"],
                        "date": r["notice"]["publication_date"],
                        "title": r["notice"]["title"],
                        "url": r["notice"]["html_url"],
                        "score": r["score"],
                    }
                    for r in b["notices"]
                ],
                "notes": [{"date": n["date"], "text": n["text"], "url": n["citation"]} for n in b["notes"]],
            }
        )
    (OUT / "watch.json").write_text(
        json.dumps({"replay": replay, "briefs": briefs}, indent=1) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    sys.exit(main())
