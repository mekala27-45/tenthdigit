"""Scout: which releases are new, and which notices bear on the catalog.

Relevance is ranked by rules first. A model second rank waits on a model key, so today the rules
decide alone. A notice is relevant at a score of two or more: one point for a watched agency, one
for a presidential document, one for naming the schedule, one for naming a chapter 99 heading, and
two for naming a heading or chapter the catalog uses.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import date
from typing import Any

from tenthdigit_watch.model import Notice, Ranked

WATCHED_AGENCIES = frozenset(
    {
        "u-s-customs-and-border-protection",
        "trade-representative-office-of-united-states",
        "international-trade-commission",
        "executive-office-of-the-president",
        "international-trade-administration",
        "commerce-department",
    }
)
THRESHOLD = 2
_CODE = re.compile(r"\b(\d{4})((?:\.\d{2}){0,3})\b")
_CHAPTER = re.compile(r"\bchapters?\s+(\d{1,2})\b", re.IGNORECASE)


def rank(notice: Notice, headings: Iterable[str]) -> Ranked:
    heads = frozenset(headings)
    chapters = frozenset(h[:2] for h in heads)
    text = f"{notice.title} {notice.abstract}"
    score = 0
    reasons: list[str] = []
    if WATCHED_AGENCIES.intersection(notice.agencies):
        score += 1
        reasons.append("from a watched agency")
    if notice.type.lower().startswith("presidential"):
        score += 1
        reasons.append("a presidential document")
    if re.search(r"harmonized tariff schedule|\bHTSUS\b", text, re.IGNORECASE):
        score += 1
        reasons.append("names the schedule")
    found = [(m.group(1), m.group(0)) for m in _CODE.finditer(text)]
    codes = {c for c, _ in found}
    named_99 = tuple(dict.fromkeys(full for c, full in found if c.startswith("99") and full != c))
    if any(c.startswith("99") for c in codes):
        score += 1
        reasons.append("names a chapter 99 heading")
    hit = sorted(c for c in codes if c in heads)
    hit += sorted(
        f"chapter {int(m.group(1)):02d}"
        for m in _CHAPTER.finditer(text)
        if f"{int(m.group(1)):02d}" in chapters
    )
    if hit:
        score += 2
        reasons.append("names a heading or chapter of the catalog")
    return Ranked(
        notice=notice,
        score=score,
        reasons=tuple(reasons),
        headings=tuple(dict.fromkeys(hit)),
        measures=named_99,
    )


def relevant(
    notices: Iterable[Notice], headings: Iterable[str], start: date, end: date
) -> tuple[Ranked, ...]:
    """Notices published after start and on or before end that score at the threshold, best first."""
    heads = tuple(headings)
    ranked = [rank(n, heads) for n in notices if start < n.publication_date <= end]
    keep = [r for r in ranked if r.score >= THRESHOLD]
    return tuple(sorted(keep, key=lambda r: (-r.score, r.notice.publication_date, r.notice.document_number)))


def new_releases(release_list: list[dict[str, Any]], known: Iterable[str], since: date) -> list[str]:
    """Release names in the live list that start on or after since and the store does not hold."""
    held = set(known)

    def start(row: dict[str, Any]) -> date:
        month, day, year = (int(x) for x in str(row.get("releaseStartDate") or "01/01/1900").split("/"))
        return date(year, month, day)

    rows = [
        r
        for r in release_list
        if r.get("name") and r["name"] not in held and r.get("releaseStartDate") and start(r) >= since
    ]
    return [r["name"] for r in sorted(rows, key=lambda r: (start(r), r["name"]))]
