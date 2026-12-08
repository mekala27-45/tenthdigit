"""The statement that appears on every surface.

Written once here. The README, every rendered document, every page of the web app, every API and
tool response reads it from this module, and a gate checks each surface for it verbatim.
"""

from __future__ import annotations

PROJECT = "Tenthdigit"

IMPORTER = "Larkfield Home Supply"

STATEMENT = (
    "Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs "
    "or legal advice. A licensed customs broker decides a classification. No employer data, code or "
    "name is used here."
)

SIMULATED = "Simulated data. Larkfield Home Supply is fictional."

REFUSAL_ADVICE = (
    "Tenthdigit cannot give legal, valuation or origin advice. Please ask a licensed customs broker."
)


def statement_markdown() -> str:
    return f"> {STATEMENT}"


def statement_payload() -> dict[str, str]:
    return {"statement": STATEMENT}


def contains_statement(text: str) -> bool:
    flat = " ".join(text.split())
    return " ".join(STATEMENT.split()) in flat
