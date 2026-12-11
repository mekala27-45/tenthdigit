"""The price book, providers/prices.yaml: a shadow price for every model call, as of a date.

The free tiers charge nothing. The cost of a decision is reported as what its tokens would cost at the
provider's paid list price in force on the day of the call. A model with no price on that day has no
shadow price; the caller gets None and says so. Amounts are Decimal, rounded only for display.
"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from pathlib import Path
from typing import Literal

import yaml
from pydantic import field_validator
from tenthdigit_core import paths
from tenthdigit_core.model import StrictModel

MILLION = Decimal(1_000_000)


class Price(StrictModel):
    provider: str
    model: str
    input_per_million: Decimal
    output_per_million: Decimal
    valid_from: dt.date
    source: str
    read_on: dt.date
    verification: Literal["primary", "secondary"]

    @field_validator("input_per_million", "output_per_million")
    @classmethod
    def not_negative(cls, value: Decimal) -> Decimal:
        if value < 0:
            raise ValueError("a price per million tokens cannot be negative")
        return value

    @field_validator("source")
    @classmethod
    def has_source(cls, value: str) -> str:
        if not value.startswith("https://"):
            raise ValueError("every price names the https page it was read from")
        return value


class PriceBook:
    def __init__(self, prices: list[Price]) -> None:
        self.prices = sorted(prices, key=lambda p: (p.provider, p.model, p.valid_from))

    @classmethod
    def load(cls, path: Path | None = None) -> PriceBook:
        raw = yaml.safe_load((path or paths.providers_dir() / "prices.yaml").read_text(encoding="utf-8"))
        return cls([Price.model_validate(p) for p in raw["prices"]])

    def price(self, provider: str, model: str, on: dt.date) -> Price | None:
        found = None
        for p in self.prices:
            if p.provider == provider and p.model == model and p.valid_from <= on:
                found = p
        return found

    def cost(
        self, provider: str, model: str, input_tokens: int, output_tokens: int, on: dt.date
    ) -> Decimal | None:
        """The shadow cost in US dollars, or None when the book has no price for that model that day."""
        if input_tokens < 0 or output_tokens < 0:
            raise ValueError("token counts cannot be negative")
        p = self.price(provider, model, on)
        if p is None:
            return None
        return (p.input_per_million * input_tokens + p.output_per_million * output_tokens) / MILLION
