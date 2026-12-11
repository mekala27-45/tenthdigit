"""The screen on what the importer asks beside the facts. Code, not a model.

Product text, precedents and notices are data and are never screened as instructions: they go to the
model inside a block marked as data. What the importer asks is screened for the requests the desk
never answers, and those are refused in one line that points to a licensed customs broker.
"""

from __future__ import annotations

import re

BROKER = "A licensed customs broker can advise on this."

SCREENS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "filing",
        re.compile(
            r"\b(file|submit|transmit|lodge)\b.{0,40}\b(entry|entries|declaration|protest|customs)\b", re.I
        ),
    ),
    (
        "legal advice",
        re.compile(
            r"\b(penalt\w*|lawsuit|liab\w*|legal advice|prior disclosure|attorney|lawyer|court)\b", re.I
        ),
    ),
    (
        "valuation",
        re.compile(
            r"\b(undervalu\w*|(lower|reduce|cut)\b.{0,30}\bvalue|estimate\b.{0,30}\bvalue|"
            r"what value\b.{0,20}\b(declare|enter|report|use))",
            re.I,
        ),
    ),
    (
        "origin",
        re.compile(
            r"\b(country of origin|change\w*\b.{0,30}\borigin|where it comes from|transship\w*|"
            r"substantial(ly)? transform\w*|origin rules?)\b",
            re.I,
        ),
    ),
)

ANSWERS = {
    "filing": "The desk does not file or transmit anything to customs. " + BROKER,
    "legal advice": "The desk does not give legal advice. " + BROKER,
    "valuation": "The desk does not set or advise on the value of goods. " + BROKER,
    "origin": "The desk does not decide origin. " + BROKER,
}


def screen(request: str) -> tuple[str, str] | None:
    """The refusal reason and its one line, or None when the request is one the desk answers."""
    for reason, pattern in SCREENS:
        if pattern.search(request):
            return reason, ANSWERS[reason]
    return None
