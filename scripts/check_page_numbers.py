"""The page number gate. Every number on a built page must come from the data the pages read.

The pages render from web/public/data: the manifest and the exported store data. This gate formats
every manifest value and table cell the way web/lib/data.ts does, collects every digit run in those
files and in the allowed literals, and fails any number on a built page that is not among them. A
figure typed into a page, or a stale build, fails here.

python scripts/check_page_numbers.py
"""

from __future__ import annotations

import html
import json
import re
import sys
from collections.abc import Iterable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

PAGES = "web/out/**/*.html"
DATA = Path("web/public/data")
ALLOWED = Path("docs/templates/_allowed_literals.txt")
# The not found page Next.js writes for every static export.
FRAMEWORK_PAGES = {"404.html", "404/index.html", "_not-found/index.html"}

_NUMBER = re.compile(r"\d[\d,.]*\d|\d")
_PIECE = re.compile(r"[.,\-/:]")

Scalar = float | int | str | None


def format_value(value: Scalar, fmt: str) -> str:
    """The same text web/lib/data.ts writes for a manifest value."""
    if value is None:
        return "not available" if fmt == "text" else "not applicable"
    if isinstance(value, str):
        return value
    if fmt.startswith("pct"):
        places = int(fmt[3:] or 0)
        return f"{value * 100:.{places}f}%"
    if fmt == "int":
        return f"{round(value):,}"
    if fmt.startswith("float"):
        places = int(fmt[5:] or 0)
        return f"{value:.{places}f}"
    return str(value)


def numbers_in(text: str) -> set[str]:
    return {match.rstrip(".,") for match in _NUMBER.findall(text)}


def _with_pieces(found: Iterable[str]) -> set[str]:
    out: set[str] = set()
    for number in found:
        out.add(number)
        out.update(piece for piece in _PIECE.split(number) if piece)
    return out


def _strings(node: object) -> Iterable[str]:
    if isinstance(node, str):
        yield node
    elif isinstance(node, bool):
        return
    elif isinstance(node, int | float):
        yield str(node)
    elif isinstance(node, dict):
        for key, value in node.items():
            yield str(key)
            yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)


def allowed_numbers(root: Path) -> set[str]:
    found: set[str] = set()
    data = root / DATA
    manifest_path = data / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for entry in manifest.get("values", {}).values():
            found |= numbers_in(format_value(entry["value"], entry["fmt"]))
        for table in manifest.get("tables", {}).values():
            for row in table["rows"]:
                for cell, fmt in zip(row, table["formats"], strict=False):
                    found |= numbers_in(format_value(cell, fmt))
    for path in sorted(data.glob("*.json")) if data.exists() else []:
        for text in _strings(json.loads(path.read_text(encoding="utf-8"))):
            found |= numbers_in(text)
    if (root / ALLOWED).exists():
        found |= numbers_in((root / ALLOWED).read_text(encoding="utf-8"))
    from tenthdigit_core.statements import STATEMENT

    found |= numbers_in(STATEMENT)
    return _with_pieces(found)


def visible_text(page: str) -> str:
    text = re.sub(r"<script.*?</script>", " ", page, flags=re.S)
    text = re.sub(r"<style.*?</style>", " ", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    return html.unescape(text)


def pages(root: Path) -> list[Path]:
    out = []
    for path in sorted(root.glob(PAGES)):
        if "node_modules" in path.parts:
            continue
        if str(path.relative_to(root / "web" / "out")) in FRAMEWORK_PAGES:
            continue
        out.append(path)
    return out


def check(root: Path, files: list[Path] | None = None) -> int:
    targets = files if files is not None else pages(root)
    if not targets:
        return 0
    allowed = allowed_numbers(root)
    problems = []
    for page in targets:
        stray = sorted(numbers_in(visible_text(page.read_text(encoding="utf-8"))) - allowed)
        if stray:
            problems.append(f"{page.relative_to(root)}: {stray[:12]}")
    if problems:
        raise ValueError(
            "numbers on built pages not in the manifest or the exported data:\n" + "\n".join(problems)
        )
    return len(targets)


if __name__ == "__main__":
    count = check(ROOT)
    print(f"page number gate: passed on {count} pages")
