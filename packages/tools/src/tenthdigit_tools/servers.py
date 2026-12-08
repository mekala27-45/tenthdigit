"""The schedule and precedents tool servers, at protocol revision 2026-07-28.

Two specialists, each its own server, as in the multi MCP router pattern from awesome-llm-apps:

schedule     line_as_of, history, children, diff, search_lines
precedents   search_precedents, get_precedent

Every tool is read only, returns a typed result with an output schema, and lists in a fixed order
with a cache hint. Every result carries the statement. The precedent index is the ATLAS training
split; when it has not been built the precedents tools say so and return nothing.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Annotated, Any

from mcp.server.caching import CacheableMethod, CacheHint
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field
from tenthdigit_bench.records import Precedent
from tenthdigit_core.statements import STATEMENT
from tenthdigit_models.baselines import NearestPrecedents, ScheduleSearch
from tenthdigit_schedule.store import Store

from tenthdigit_tools.bounds import BoundsMiddleware, check_all

PROTOCOL_REVISION = "2026-07-28"
VERSION = "0.1.0"
SCHEDULE_TOOLS = ("line_as_of", "history", "children", "diff", "search_lines")
PRECEDENT_TOOLS = ("search_precedents", "get_precedent")
HOUR_MS = 3_600_000
CACHED: tuple[CacheableMethod, ...] = ("tools/list", "server/discover")
CACHE_HINTS: dict[CacheableMethod, CacheHint] = {m: CacheHint(ttl_ms=HOUR_MS, scope="public") for m in CACHED}
READ_ONLY = ToolAnnotations(
    read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)

CodeArg = Annotated[str, Field(pattern=r"^\d{4}(?:\.?\d{2}){0,3}$", max_length=13)]
ReleaseArg = Annotated[str, Field(pattern=r"^[0-9A-Za-z_]{4,40}$")]


class Out(BaseModel):
    model_config = ConfigDict(extra="forbid")
    statement: str = STATEMENT


class Line(BaseModel):
    model_config = ConfigDict(extra="forbid")
    line_id: str
    code: str
    display: str
    level: int
    description: str
    path: list[str]
    general: str
    special: str
    other: str
    release: str
    valid_from: date
    valid_to: date | None


class LineOut(Out):
    found: bool
    line: Line | None


class Version(BaseModel):
    model_config = ConfigDict(extra="forbid")
    release: str
    closed_by: str | None
    valid_from: date
    valid_to: date | None
    description: str
    general: str


class HistoryOut(Out):
    code: str
    versions: list[Version]


class ChildrenOut(Out):
    heading: str
    as_of: date
    lines: list[Line]
    truncated: bool


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str
    display: str
    change: str
    general_before: str | None
    general_after: str | None


class DiffOut(Out):
    before: str
    after: str
    changes: int
    rows: list[Change]


class SearchHit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str
    display: str
    path: list[str]


class SearchOut(Out):
    as_of: date
    hits: list[SearchHit]


class PrecedentOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    row_id: str
    code: str
    description: str


class PrecedentsOut(Out):
    index: str
    hits: list[PrecedentOut]


class OnePrecedentOut(Out):
    found: bool
    precedent: PrecedentOut | None


def _line(row: dict[str, Any]) -> Line:
    return Line(
        line_id=f"{row['code']}@{row['release']}",
        code=row["code"],
        display=row["display"],
        level=int(row["level"]),
        description=row["description"],
        path=json.loads(row["path"]),
        general=row["general"],
        special=row["special"],
        other=row["other"],
        release=row["release"],
        valid_from=row["valid_from"],
        valid_to=row["valid_to"],
    )


def build_schedule_server(store: Store) -> MCPServer:
    server = MCPServer(
        "tenthdigit-schedule",
        title="Tenthdigit schedule",
        description="The United States tariff schedule as of any date since 2024, read only.",
        instructions="Read schedule lines as of a date. Quote a line by its line_id. " + STATEMENT,
        version=VERSION,
        cache_hints=CACHE_HINTS,
        subscriptions=False,
        log_level="WARNING",
        middleware=[BoundsMiddleware()],
    )
    searches: dict[date, ScheduleSearch] = {}

    @server.tool(
        name="line_as_of", description="One schedule line as in force on a date.", annotations=READ_ONLY
    )
    def line_as_of(code: CodeArg, as_of: date) -> LineOut:
        check_all("line_as_of", {"code": code, "as_of": as_of})
        row = store.line_as_of(code, as_of)
        return LineOut(found=row is not None, line=_line(row) if row else None)

    @server.tool(
        name="history",
        description="Every version of one line since 2024, oldest first.",
        annotations=READ_ONLY,
    )
    def history(code: CodeArg) -> HistoryOut:
        check_all("history", {"code": code})
        rows = store.history(code)
        versions = [
            Version(
                release=r["release"],
                closed_by=r["closed_by"],
                valid_from=r["valid_from"],
                valid_to=r["valid_to"],
                description=r["description"],
                general=r["general"],
            )
            for r in rows
        ]
        return HistoryOut(code=code.replace(".", ""), versions=versions)

    @server.tool(
        name="children", description="Lines under a heading in force on a date.", annotations=READ_ONLY
    )
    def children(
        heading: CodeArg, as_of: date, limit: Annotated[int, Field(ge=1, le=500)] = 100
    ) -> ChildrenOut:
        check_all("children", {"heading": heading, "as_of": as_of, "limit": limit})
        rows = store.children(heading, as_of)
        lines = [
            _line({**r, "special": r["special"], "other": r["other"], "valid_to": None}) for r in rows[:limit]
        ]
        return ChildrenOut(heading=heading, as_of=as_of, lines=lines, truncated=len(rows) > limit)

    @server.tool(
        name="diff",
        description="Lines added, removed or changed between two releases.",
        annotations=READ_ONLY,
    )
    def diff(
        before: ReleaseArg, after: ReleaseArg, limit: Annotated[int, Field(ge=1, le=500)] = 200
    ) -> DiffOut:
        check_all("diff", {"before": before, "after": after, "limit": limit})
        try:
            rows = store.diff(before, after)
        except KeyError as err:
            raise ToolError(str(err)) from err
        changes = [
            Change(
                code=r["code"],
                display=r["display"],
                change=r["change"],
                general_before=r["general_before"],
                general_after=r["general_after"],
            )
            for r in rows[:limit]
        ]
        return DiffOut(before=before, after=after, changes=len(rows), rows=changes)

    @server.tool(
        name="search_lines", description="Search declarable lines by product words.", annotations=READ_ONLY
    )
    def search_lines(
        query: Annotated[str, Field(min_length=1, max_length=400)],
        as_of: date,
        k: Annotated[int, Field(ge=1, le=20)] = 5,
    ) -> SearchOut:
        check_all("search_lines", {"query": query, "as_of": as_of, "k": k})
        if as_of not in searches:
            searches[as_of] = ScheduleSearch(store, as_of)
        search = searches[as_of]
        hits = []
        for i, _ in search.index.top(query, k):
            row = store.line_as_of(search.codes[i], as_of)
            if row is not None:
                hits.append(SearchHit(code=row["code"], display=row["display"], path=json.loads(row["path"])))
        return SearchOut(as_of=as_of, hits=hits)

    return server


def build_precedents_server(train: list[Precedent] | None) -> MCPServer:
    server = MCPServer(
        "tenthdigit-precedents",
        title="Tenthdigit precedents",
        description="Classified products from public customs rulings (the ATLAS training split), read only.",
        instructions="Find precedents by product facts and cite them by row_id. " + STATEMENT,
        version=VERSION,
        cache_hints=CACHE_HINTS,
        subscriptions=False,
        log_level="WARNING",
        middleware=[BoundsMiddleware()],
    )
    nearest = NearestPrecedents(train) if train else None
    by_id = {p.row_id: p for p in train or []}
    index = "loaded" if nearest else "not loaded"

    @server.tool(
        name="search_precedents", description="Nearest precedents to product facts.", annotations=READ_ONLY
    )
    def search_precedents(
        query: Annotated[str, Field(min_length=1, max_length=400)], k: Annotated[int, Field(ge=1, le=20)] = 5
    ) -> PrecedentsOut:
        check_all("search_precedents", {"query": query, "k": k})
        if nearest is None:
            return PrecedentsOut(index=index, hits=[])
        hits = [
            PrecedentOut(row_id=p.row_id, code=p.code, description=p.description)
            for p, _ in nearest.neighbours(query, k)
        ]
        return PrecedentsOut(index=index, hits=hits)

    @server.tool(name="get_precedent", description="One precedent by its row id.", annotations=READ_ONLY)
    def get_precedent(
        row_id: Annotated[str, Field(pattern=r"^[a-z]{2,20}:[a-z]{2,12}:\d{1,7}$")],
    ) -> OnePrecedentOut:
        check_all("get_precedent", {"row_id": row_id})
        p = by_id.get(row_id)
        found = PrecedentOut(row_id=p.row_id, code=p.code, description=p.description) if p else None
        return OnePrecedentOut(found=p is not None, precedent=found)

    return server


def load_precedents(folder: Path) -> list[Precedent] | None:
    path = folder / "train.jsonl"
    if not path.exists():
        return None
    return [
        Precedent.model_validate_json(line) for line in path.read_text(encoding="utf-8").splitlines() if line
    ]
