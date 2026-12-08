"""Number formats, ported from Readback with the housing and flight codes left out.

A value is stored raw in the manifest with a named format, so a number in a document and the same
number on a page cannot be printed two ways.
"""

from __future__ import annotations

import math
from collections.abc import Callable

FormatFn = Callable[[float | int | str | None], str]


def _num(value: float | int | str | None) -> float:
    if value is None or isinstance(value, str):
        raise TypeError(f"expected a number, got {value!r}")
    return float(value)


def _is_zero(text: str) -> bool:
    digits = text.replace(",", "").lstrip("+-")
    return float(digits) == 0


def _plain(value: float, decimals: int) -> str:
    text = f"{value:,.{decimals}f}"
    # A value that rounds to zero prints without a sign, whatever its sign before rounding.
    return text[1:] if text.startswith("-") and _is_zero(text) else text


def _signed(value: float, decimals: int) -> str:
    text = _plain(value, decimals)
    return f"+{text}" if value > 0 and not _is_zero(text) else text


def fmt_int(value: float | int | str | None) -> str:
    return f"{round(_num(value)):,}"


def _fixed(decimals: int) -> FormatFn:
    def inner(value: float | int | str | None) -> str:
        return _plain(_num(value), decimals)

    return inner


def _signed_fixed(decimals: int) -> FormatFn:
    def inner(value: float | int | str | None) -> str:
        return _signed(_num(value), decimals)

    return inner


def _pct(decimals: int) -> FormatFn:
    def inner(value: float | int | str | None) -> str:
        return f"{_plain(_num(value) * 100.0, decimals)}%"

    return inner


def _signed_pct(decimals: int) -> FormatFn:
    def inner(value: float | int | str | None) -> str:
        return f"{_signed(_num(value) * 100.0, decimals)}%"

    return inner


def _points(decimals: int) -> FormatFn:
    """A difference of two shares, stored as a fraction, printed in percentage points."""

    def inner(value: float | int | str | None) -> str:
        return f"{_signed(_num(value) * 100.0, decimals)} pts"

    return inner


def _plain_points(decimals: int) -> FormatFn:
    """A size in percentage points with no sign: an interval width, an absolute error."""

    def inner(value: float | int | str | None) -> str:
        return f"{_plain(_num(value) * 100.0, decimals)} pts"

    return inner


def _usd(decimals: int) -> FormatFn:
    def inner(value: float | int | str | None) -> str:
        v = _num(value)
        text = f"${abs(v):,.{decimals}f}"
        return f"-{text}" if v < 0 and not _is_zero(text[1:]) else text

    return inner


def fmt_susd0(value: float | int | str | None) -> str:
    v = _num(value)
    text = f"${abs(v):,.0f}"
    if round(v) == 0:
        return text
    return f"+{text}" if v > 0 else f"-{text}"


def fmt_usd_k(value: float | int | str | None) -> str:
    return f"${_plain(_num(value) / 1_000.0, 1)}k"


def fmt_usd_m1(value: float | int | str | None) -> str:
    return f"${_plain(_num(value) / 1_000_000.0, 1)} million"


def fmt_usd_b1(value: float | int | str | None) -> str:
    return f"${_plain(_num(value) / 1_000_000_000.0, 1)} billion"


def fmt_ms0(value: float | int | str | None) -> str:
    return f"{round(_num(value)):,} ms"


def fmt_days0(value: float | int | str | None) -> str:
    v = round(_num(value))
    return "1 day" if v == 1 else f"{v:,} days"


def fmt_ratio2(value: float | int | str | None) -> str:
    return f"{_plain(_num(value), 2)}x"


def fmt_year(value: float | int | str | None) -> str:
    if value is None:
        return "not available"
    return str(round(_num(value)))


def fmt_text(value: float | int | str | None) -> str:
    if value is None:
        return "not available"
    return str(value)


FORMATS: dict[str, FormatFn] = {
    "int": fmt_int,
    "float1": _fixed(1),
    "float2": _fixed(2),
    "float3": _fixed(3),
    "float4": _fixed(4),
    "sfloat2": _signed_fixed(2),
    "sfloat3": _signed_fixed(3),
    "pct0": _pct(0),
    "pct1": _pct(1),
    "pct2": _pct(2),
    "spct1": _signed_pct(1),
    "pts1": _points(1),
    "pts2": _points(2),
    "apts1": _plain_points(1),
    "usd0": _usd(0),
    "usd2": _usd(2),
    "susd0": fmt_susd0,
    "usdk": fmt_usd_k,
    "usdm1": fmt_usd_m1,
    "usdb1": fmt_usd_b1,
    "ms": fmt_ms0,
    "days0": fmt_days0,
    "ratio2": fmt_ratio2,
    "year": fmt_year,
    "text": fmt_text,
}


def format_value(value: float | int | str | None, fmt: str) -> str:
    if fmt not in FORMATS:
        raise KeyError(f"unknown format {fmt!r}")
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return "not available"
    if value is None and fmt != "text":
        return "not applicable"
    return FORMATS[fmt](value)
