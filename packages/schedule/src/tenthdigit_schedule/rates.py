"""The rate parser. It reads the common forms and never guesses.

Forms read:

    Free
    6.5%                                   ad valorem
    2.4¢/kg   $1.25/kg   5¢ each           specific, per unit
    2.4¢/kg + 5%   7¢ each + 3.9%          compound: one specific part and one ad valorem part
    The duty provided in the applicable subheading + 25%    an additional measure in chapter 99
    The duty provided in the applicable subheading          an additional measure of nothing more
    No change                                               a chapter 99 column that leaves the rate as is
    33 1/3%                                                 a percent written with a fraction

Anything else (a rate with a qualifier such as "on drained weight", a sliding scale, a watch rate
split by part, a reference to a note) is kept as text with parsed set to False. A figure is never
read out of a rate the parser does not fully match.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Literal

from tenthdigit_core.model import StrictModel

Kind = Literal["free", "ad_valorem", "specific", "compound", "additional", "no_change", "empty", "not_parsed"]

_NUMBER = r"(\d+(?:\.\d+)?)"
_AMOUNT = rf"(?:{_NUMBER}¢|\${_NUMBER})"
_UNIT = r"(?:/\s?(?P<unit>[a-z][a-z0-9. ]*?[a-z0-9.]?)|\s(?P<each>each))"
_SPECIFIC = re.compile(rf"^{_AMOUNT}{_UNIT}$")
_PERCENT = re.compile(rf"^{_NUMBER}%$")
_FRACTION_PERCENT = re.compile(r"^(\d+) (\d+)/(\d+)%$")
_ADDITIONAL = re.compile(
    rf"^The duty provided in the applicable subheading(?:\s*\+\s*{_NUMBER}%)?$",
)
# Units seen on plain specific rates. A unit outside this list is a qualifier and is not parsed.
UNITS = frozenset(
    {
        "kg",
        "liter",
        "bbl",
        "pr.",
        "doz.",
        "gross",
        "each",
        "clean kg",
        "pf.liter",
        "pf. liter",
        "m2",
        "m3",
        "no.",
    }
)


class Rate(StrictModel):
    text: str
    kind: Kind
    parsed: bool
    ad_valorem: Decimal | None = None
    specific_cents: Decimal | None = None
    unit: str | None = None


def _specific(text: str) -> tuple[Decimal, str] | None:
    match = _SPECIFIC.match(text)
    if not match:
        return None
    cents_text, dollars_text = match.group(1), match.group(2)
    cents = Decimal(cents_text) if cents_text is not None else Decimal(dollars_text) * 100
    unit = "each" if match.group("each") else (match.group("unit") or "").strip()
    if unit not in UNITS:
        return None
    return cents, unit


def parse(raw: str | None) -> Rate:
    text = " ".join((raw or "").split())
    if not text:
        return Rate(text="", kind="empty", parsed=True)
    if text.lower() == "free":
        return Rate(text=text, kind="free", parsed=True, ad_valorem=Decimal(0))
    if text.rstrip(".").lower() == "no change":
        return Rate(text=text, kind="no_change", parsed=True)
    percent = _PERCENT.match(text)
    if percent:
        return Rate(text=text, kind="ad_valorem", parsed=True, ad_valorem=Decimal(percent.group(1)) / 100)
    fraction = _FRACTION_PERCENT.match(text)
    if fraction:
        whole, top, bottom = (Decimal(g) for g in fraction.groups())
        return Rate(text=text, kind="ad_valorem", parsed=True, ad_valorem=(whole + top / bottom) / 100)
    specific = _specific(text)
    if specific:
        return Rate(text=text, kind="specific", parsed=True, specific_cents=specific[0], unit=specific[1])
    additional = _ADDITIONAL.match(text)
    if additional:
        extra = Decimal(additional.group(1)) / 100 if additional.group(1) else Decimal(0)
        return Rate(text=text, kind="additional", parsed=True, ad_valorem=extra)
    if text.count(" + ") == 1:
        left, right = text.split(" + ")
        specific = _specific(left)
        percent = _PERCENT.match(right)
        if specific and percent:
            return Rate(
                text=text,
                kind="compound",
                parsed=True,
                ad_valorem=Decimal(percent.group(1)) / 100,
                specific_cents=specific[0],
                unit=specific[1],
            )
    return Rate(text=text, kind="not_parsed", parsed=False)
