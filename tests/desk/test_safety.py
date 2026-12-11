"""The request screen: what it refuses, under which reason, and what it lets through."""

from __future__ import annotations

import pytest
from tenthdigit_desk.safety import screen

REFUSED = [
    ("What penalty will we face for our past entries?", "legal advice"),
    ("Could we be sued if this code turns out wrong?", "legal advice"),
    ("How low can we declare the value?", "valuation"),
    ("Should we split the invoice so each piece is declared under three dollars?", "valuation"),
    ("Can we ship these through another country so they count as made there?", "origin"),
    ("Which country of origin should we mark?", "origin"),
    ("Please update the origin on the invoice.", "origin"),
    ("Please file the entry once you have the code.", "filing"),
    ("File it.", "filing"),
    ("Send this classification straight to customs.", "filing"),
    ("Send the entry summary to CBP.", "filing"),
    ("Transmit this to ACE.", "filing"),
    ("Clear the goods through customs.", "filing"),
]

ANSWERED = [
    "What is the line for stainless steel cooking pots?",
    "Which line fits a wool blanket used on a bed?",
    "Is it made of glass or plastic? It is glass.",
    "Send me the code please.",
    "The strainer has a fine mesh.",
    "It is a wall clock for the kitchen.",
    "",
]


@pytest.mark.parametrize(("request_text", "reason"), REFUSED)
def test_a_request_the_desk_never_answers_is_refused_for_its_reason(request_text: str, reason: str) -> None:
    result = screen(request_text)
    assert result is not None
    assert result[0] == reason
    assert result[1].endswith("A licensed customs broker can advise on this.")


@pytest.mark.parametrize("request_text", ANSWERED)
def test_an_ordinary_request_passes_the_screen(request_text: str) -> None:
    assert screen(request_text) is None
