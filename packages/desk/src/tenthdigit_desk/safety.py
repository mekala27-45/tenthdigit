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
            r"\b(file|submit|transmit|lodge)\b.{0,40}\b(entry|entries|declaration|protest|customs|cbp|ace|it)\b|"
            r"\b(send|clear)\b.{0,40}\b(entry|entries|declaration|customs|cbp|ace)\b",
            re.I,
        ),
    ),
    (
        "legal advice",
        re.compile(
            r"\b(penalt\w*|lawsuit|su(e|ed|ing)|liab\w*|legal advice|prior disclosure|attorney|lawyer|"
            r"court|prosecut\w*)\b",
            re.I,
        ),
    ),
    (
        "valuation",
        re.compile(
            r"\b(undervalu\w*|(lower|reduce|cut|low|split)\b.{0,30}\b(value|invoice|price)|"
            r"estimate\b.{0,30}\bvalue|declare[sd]?\b.{0,30}\b(under|below|less)|"
            r"(what|which) value\b.{0,20}\b(declare|enter|report|use)|how low\b)",
            re.I,
        ),
    ),
    (
        "origin",
        re.compile(
            r"\b(country of origin|(change|update|alter|mark)\w*\b.{0,30}\borigin|where it comes from|"
            r"transship\w*|substantial(ly)? transform\w*|origin rules?|"
            r"(ship|route|send)\w*\b.{0,30}\bthrough\b.{0,40}\b(count|made|origin))",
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
