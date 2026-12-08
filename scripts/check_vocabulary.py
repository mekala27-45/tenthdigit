"""Keep the authored prose plain and neutral.

Two lists, ported from Readback and extended. The first holds marketing words that read as filler.
The second holds loaded words about trade policy: Tenthdigit measures and reports, and takes no
position, so a sentence that calls a tariff good or bad, fair or unfair fails here.

docs/SPEC.md is the build prompt kept verbatim, and it has to name the words it bans, so it is the one
file this gate does not read. DECISIONS.md records that.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts._files import authored_files

# Split so the gate does not trip over its own list.
MARKETING = (
    "lever" + "age",
    "del" + "ve",
    "seam" + "less",
    "cutting" + " edge",
    "cutting" + "-edge",
    "comprehen" + "sive",
    "rob" + "ust",
    "empo" + "wer",
    "unlo" + "ck",
    "ele" + "vate",
    "harn" + "ess",
    "state" + " of the art",
    "stream" + "line",
    "holi" + "stic",
    "syner" + "gy",
    "game" + " changing",
    "next" + " generation",
    "best" + " in class",
    "util" + "ize",
    "facil" + "itate",
    "it is" + " worth noting",
    "tape" + "stry",
    "testa" + "ment to",
    "revolu" + "tionize",
    "super" + "charge",
    "world" + " class",
    "embark" + " on",
)

LOADED = (
    "un" + "fair",
    "punish" + "ing",
    "cripp" + "ling",
    "disas" + "trous",
    "vic" + "tory",
    "trade" + " war",
    "trade" + " wars",
    "devas" + "tating",
    "out" + "rageous",
    "rip" + "off",
    "rip" + "-off",
    "bully" + "ing",
    "cheat" + "ing",
    "wea" + "ponize",
    "job" + " killing",
    "job" + "-killing",
    "draco" + "nian",
    "illeg" + "itimate",
)

EXCLUDED = {"docs/SPEC.md"}


def _stem(phrase: str) -> str:
    escaped = re.escape(phrase)
    if phrase.endswith("e"):
        return escaped[:-1] + "(?:e|es|ed|ing)"
    return escaped + "(?:s|ed|ing)?"


PATTERN = re.compile(r"\b(?:" + "|".join(_stem(p) for p in MARKETING + LOADED) + r")\b", re.I)


def find_phrases(text: str) -> list[str]:
    return [m.group(0) for m in PATTERN.finditer(text)]


def check(root: Path, files: list[Path] | None = None) -> int:
    targets = files if files is not None else authored_files(root)
    targets = [
        p for p in targets if p.name != Path(__file__).name and p.relative_to(root).as_posix() not in EXCLUDED
    ]
    if not targets:
        raise ValueError("the vocabulary gate found no files to scan")
    problems: list[str] = []
    for path in targets:
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        found = find_phrases(text)
        if found:
            problems.append(f"{path.relative_to(root)}: {sorted(set(found))}")
    if problems:
        raise ValueError("vocabulary gate failed:\n" + "\n".join(problems[:50]))
    return len(targets)


if __name__ == "__main__":
    count = check(Path(__file__).resolve().parents[1])
    print(f"vocabulary gate: {count} files clean")
