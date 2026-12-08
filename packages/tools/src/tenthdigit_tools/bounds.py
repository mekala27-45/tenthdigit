"""Bounds on every tool parameter, enforced twice.

Each tool declares its parameters with these limits, so a call outside them fails validation. The
same limits are checked again in a middleware that sees the raw arguments before validation, so a
change to one tool's signature cannot quietly loosen a bound. A hostile string can only ever arrive
as a parameter value, and only one that fits its pattern and length.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import CallToolResult, TextContent

CODE = re.compile(r"^\d{4}(?:\.?\d{2}){0,3}$")
RELEASE = re.compile(r"^[0-9A-Za-z_]{4,40}$")
ROW_ID = re.compile(r"^[a-z]{2,20}:[a-z]{2,12}:\d{1,7}$")
FIRST_DAY = date(2024, 1, 1)


@dataclass(frozen=True)
class Bound:
    kind: str
    max_length: int = 0
    low: int = 0
    high: int = 0


BOUNDS: dict[str, dict[str, Bound]] = {
    "line_as_of": {"code": Bound("code"), "as_of": Bound("date")},
    "history": {"code": Bound("code")},
    "children": {"heading": Bound("code"), "as_of": Bound("date"), "limit": Bound("int", low=1, high=500)},
    "diff": {"before": Bound("release"), "after": Bound("release"), "limit": Bound("int", low=1, high=500)},
    "search_lines": {
        "query": Bound("text", max_length=400),
        "as_of": Bound("date"),
        "k": Bound("int", low=1, high=20),
    },
    "search_precedents": {"query": Bound("text", max_length=400), "k": Bound("int", low=1, high=20)},
    "get_precedent": {"row_id": Bound("row_id")},
}


def check(tool: str, name: str, value: Any) -> None:
    bound = BOUNDS.get(tool, {}).get(name)
    if bound is None:
        raise ToolError(f"{tool} takes no parameter named {name}")
    text = str(value)
    if bound.kind == "code" and not CODE.match(text):
        raise ToolError(f"{name} must be a schedule code such as 9403.60.80.81")
    if bound.kind == "release" and not RELEASE.match(text):
        raise ToolError(f"{name} must be a release name such as 2026HTSRev24")
    if bound.kind == "row_id" and not ROW_ID.match(text):
        raise ToolError(f"{name} must be a precedent id such as atlas:train:123")
    if bound.kind == "text" and not (1 <= len(text) <= bound.max_length):
        raise ToolError(f"{name} must be between 1 and {bound.max_length} characters")
    if bound.kind == "int":
        try:
            number = int(value)
        except (TypeError, ValueError) as err:
            raise ToolError(f"{name} must be a whole number") from err
        if not bound.low <= number <= bound.high:
            raise ToolError(f"{name} must be between {bound.low} and {bound.high}")
    if bound.kind == "date":
        try:
            day = value if isinstance(value, date) else date.fromisoformat(text)
        except ValueError as err:
            raise ToolError(f"{name} must be a date written YYYY-MM-DD") from err
        if not FIRST_DAY <= day <= date.today():
            raise ToolError(f"{name} must fall between {FIRST_DAY.isoformat()} and today")


def check_all(tool: str, arguments: dict[str, Any]) -> None:
    for name, value in arguments.items():
        check(tool, name, value)


class BoundsMiddleware:
    """Checks the raw arguments of every tools/call against BOUNDS before the SDK validates them.

    It runs outside the tool, so it answers a refusal itself, as a tool result marked as an error
    with the reason, and the tool is never called.
    """

    async def __call__(self, ctx: Any, call_next: Any) -> Any:
        if getattr(ctx, "method", None) == "tools/call":
            params = ctx.params if isinstance(ctx.params, dict) else {}
            tool = str(params.get("name", ""))
            if tool in BOUNDS:
                try:
                    check_all(tool, dict(params.get("arguments") or {}))
                except ToolError as err:
                    return CallToolResult(content=[TextContent(type="text", text=str(err))], is_error=True)
        return await call_next(ctx)
