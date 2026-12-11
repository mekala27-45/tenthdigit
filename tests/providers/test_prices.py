"""The price book: a shadow price as of a date, never a guess."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st
from pydantic import ValidationError
from tenthdigit_providers.prices import Price, PriceBook

DAY = dt.date(2026, 12, 11)


def book() -> PriceBook:
    return PriceBook.load()


def test_every_price_in_the_book_names_its_page_and_date() -> None:
    for p in book().prices:
        assert p.source.startswith("https://") and p.read_on <= dt.date.today()


def test_the_cost_of_a_call_is_tokens_times_the_list_price() -> None:
    cost = book().cost("groq", "openai/gpt-oss-120b", 1_000_000, 1_000_000, DAY)
    assert cost == Decimal("0.75")


def test_a_model_with_no_price_has_no_shadow_cost() -> None:
    assert book().cost("groq", "a-model-not-in-the-book", 100, 20, DAY) is None


def test_a_call_before_the_first_price_has_no_shadow_cost() -> None:
    assert book().cost("groq", "openai/gpt-oss-120b", 100, 20, dt.date(2026, 1, 1)) is None


def test_a_later_price_replaces_an_earlier_one_from_its_date() -> None:
    base = {"provider": "p", "model": "m", "source": "https://example.org", "verification": "primary"}
    old = Price(**base, input_per_million="1", output_per_million="1", valid_from=DAY, read_on=DAY)
    new = Price(
        **base,
        input_per_million="2",
        output_per_million="2",
        valid_from=DAY + dt.timedelta(days=30),
        read_on=DAY,
    )
    b = PriceBook([new, old])
    assert b.cost("p", "m", 1_000_000, 0, DAY) == Decimal(1)
    assert b.cost("p", "m", 1_000_000, 0, DAY + dt.timedelta(days=31)) == Decimal(2)


def test_a_price_without_a_page_does_not_load() -> None:
    with pytest.raises(ValidationError):
        Price(
            provider="p",
            model="m",
            input_per_million="1",
            output_per_million="1",
            valid_from=DAY,
            source="read somewhere",
            read_on=DAY,
            verification="secondary",
        )


@given(st.integers(min_value=0, max_value=10**7), st.integers(min_value=0, max_value=10**7))
def test_a_shadow_cost_is_never_negative_and_grows_with_tokens(tin: int, tout: int) -> None:
    b = book()
    cost = b.cost("gemini", "gemini-2.5-flash-lite", tin, tout, DAY)
    more = b.cost("gemini", "gemini-2.5-flash-lite", tin + 1, tout, DAY)
    assert cost is not None and more is not None and Decimal(0) <= cost <= more
