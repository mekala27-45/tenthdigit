"""The rate parser reads the common forms and keeps everything else as text, unparsed."""

from __future__ import annotations

from decimal import Decimal

import pytest
from tenthdigit_schedule.rates import parse


@pytest.mark.parametrize(
    ("text", "kind", "ad_valorem", "cents", "unit"),
    [
        ("Free", "free", Decimal(0), None, None),
        ("6.5%", "ad_valorem", Decimal("0.065"), None, None),
        ("33 1/3%", "ad_valorem", (Decimal(33) + Decimal(1) / Decimal(3)) / 100, None, None),
        ("2.4¢/kg", "specific", None, Decimal("2.4"), "kg"),
        ("$1.25/kg", "specific", None, Decimal("125.00"), "kg"),
        ("$1.27/m3", "specific", None, Decimal("127.00"), "m3"),
        ("5¢ each", "specific", None, Decimal(5), "each"),
        ("2.4¢/kg + 5%", "compound", Decimal("0.05"), Decimal("2.4"), "kg"),
        ("7¢/pr. + 3.9%", "compound", Decimal("0.039"), Decimal(7), "pr."),
        ("The duty provided in the applicable subheading + 25%", "additional", Decimal("0.25"), None, None),
        ("The duty provided in the applicable subheading", "additional", Decimal(0), None, None),
        ("No change", "no_change", None, None, None),
        ("", "empty", None, None, None),
    ],
)
def test_common_forms_parse(
    text: str, kind: str, ad_valorem: Decimal | None, cents: Decimal | None, unit: str | None
) -> None:
    rate = parse(text)
    assert (rate.kind, rate.parsed, rate.ad_valorem, rate.specific_cents, rate.unit) == (
        kind,
        True,
        ad_valorem,
        cents,
        unit,
    )


@pytest.mark.parametrize(
    "text",
    [
        "3¢/kg on drained weight",
        "37.5¢/kg less 0.020668¢/kg for each degree under 100 degrees",
        "5¢ each + 6% on the case + 5.3% on the strap, band or bracelet",
        "See additional U.S. note 4",
        "2¢/furlong",
        "The rate applicable to each garment in the ensemble if separately entered",
    ],
)
def test_anything_else_is_kept_as_text_and_not_parsed(text: str) -> None:
    rate = parse(text)
    assert rate.kind == "not_parsed" and rate.parsed is False
    assert rate.ad_valorem is None and rate.specific_cents is None
    assert rate.text == text


def test_whitespace_inside_a_rate_is_folded_before_parsing() -> None:
    assert parse("  2.4¢/kg  +  5% ").kind == "compound"
