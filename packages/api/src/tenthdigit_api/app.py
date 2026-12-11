"""The service: one typed contract over the floor and the schedule store.

POST /classify      product facts and an as of date to ranked candidates, or a reason to abstain
GET  /schedule/line/{code}       one line as of a date
GET  /schedule/history/{code}    every version of one line
GET  /schedule/diff              lines added, removed or changed between two releases
GET  /health                     the statement and what the service has loaded
POST /desk/cases                 start a desk case; the turn and its typed views
POST /desk/cases/{id}/resume     answer the case's question, or approve it as a compliance manager
GET  /desk/cases/{id}            the views for where a case stands
POST /mcp/schedule               the schedule tool server, streamable HTTP, stateless
POST /mcp/precedents             the precedents tool server, streamable HTTP, stateless

Every response carries the statement. Every answer from /classify is written to the answer log
before it is returned. The desk writes its checkpoints and the house precedents. No endpoint writes
anything else, and none runs a free form query.
"""

from __future__ import annotations

import contextlib
import os
from collections.abc import AsyncIterator
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any

from fastapi import FastAPI, HTTPException, Query
from fastapi import Path as PathParam
from fastapi.middleware.cors import CORSMiddleware
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import Field
from tenthdigit_core.model import StrictModel
from tenthdigit_core.statements import STATEMENT
from tenthdigit_models.floor import Floor, FloorAnswer, FloorConfig, ProductFacts
from tenthdigit_schedule.store import Store
from tenthdigit_tools.servers import build_precedents_server, build_schedule_server, load_precedents

from tenthdigit_api.db import AnswerLog, engine
from tenthdigit_api.desk import DeskService, router

VERSION = "0.1.0"
ROOT = Path(__file__).resolve().parents[4]
CODE = r"^\d{4}(?:\.?\d{2}){0,3}$"
RELEASE = r"^[0-9A-Za-z_]{4,40}$"
FIRST_DAY = date(2024, 1, 1)

Code = Annotated[str, PathParam(pattern=CODE, max_length=13)]


class ClassifyRequest(StrictModel):
    facts: ProductFacts
    as_of: date = Field(default_factory=date.today)


class ClassifyResponse(StrictModel):
    statement: str
    answer_id: str
    answer: FloorAnswer


def store_folder() -> Path:
    return Path(os.environ.get("TENTHDIGIT_SCHEDULE_STORE", str(ROOT / "data" / "stores" / "schedule")))


@lru_cache(maxsize=1)
def shared_store() -> Store:
    return Store(store_folder())


def bounded(as_of: date) -> date:
    if as_of < FIRST_DAY or as_of > date.today():
        raise HTTPException(422, f"as_of must fall between {FIRST_DAY.isoformat()} and today")
    return as_of


def allowed_hosts() -> list[str]:
    hosts = ["localhost", "localhost:*", "127.0.0.1", "127.0.0.1:*", "testserver"]
    for h in os.environ.get("TENTHDIGIT_PUBLIC_HOSTS", "").split(","):
        if h.strip():
            hosts += [h.strip(), f"{h.strip()}:*"]
    return hosts


class ToolRoutes:
    """Send each tool server's path to its own streamable HTTP app; anything else is not found."""

    def __init__(self, apps: dict[str, Any]) -> None:
        self.apps = apps

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        app = self.apps.get(scope.get("path", "").rstrip("/"))
        if app is None:
            await send(
                {"type": "http.response.start", "status": 404, "headers": [(b"content-type", b"text/plain")]}
            )
            await send({"type": "http.response.body", "body": b"not found"})
            return
        await app(scope, receive, send)


def create_app() -> FastAPI:
    store = shared_store()
    floor = Floor(store=store, config=FloorConfig.load(ROOT / "config" / "floor.json"))
    log = AnswerLog(engine())
    precedents_folder = Path(
        os.environ.get("TENTHDIGIT_PRECEDENTS", str(ROOT / "data" / "stores" / "precedents"))
    )
    servers = {
        "/mcp/schedule": build_schedule_server(store),
        "/mcp/precedents": build_precedents_server(load_precedents(precedents_folder)),
    }
    security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=allowed_hosts(),
        allowed_origins=["http://localhost:*", "http://127.0.0.1:*", "https://tenthdigit.vercel.app"],
    )
    tool_apps = {
        path: server.streamable_http_app(
            streamable_http_path=path, stateless_http=True, json_response=True, transport_security=security
        )
        for path, server in servers.items()
    }

    @contextlib.asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with contextlib.AsyncExitStack() as stack:
            for server in servers.values():
                await stack.enter_async_context(server.session_manager.run())
            yield

    app = FastAPI(title="Tenthdigit", version=VERSION, docs_url=None, redoc_url=None, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "https://tenthdigit.vercel.app"],
        allow_methods=["GET", "POST"],
        allow_headers=["content-type", "mcp-protocol-version", "mcp-method", "mcp-name"],
    )

    @app.get("/health")
    def health() -> dict[str, Any]:
        releases = store.releases()
        return {
            "statement": STATEMENT,
            "status": "ok",
            "version": VERSION,
            "releases": len(releases),
            "newest_release": releases[-1]["release"] if releases else None,
            "precedent_index": "loaded" if floor.precedents is not None else "not loaded",
        }

    @app.post("/classify")
    def classify(request: ClassifyRequest) -> ClassifyResponse:
        as_of = bounded(request.as_of)
        answer = floor.classify(request.facts, as_of)
        payload = answer.model_dump(mode="json")
        answer_id = log.write("classify", as_of.isoformat(), request.model_dump(mode="json"), payload)
        return ClassifyResponse(statement=STATEMENT, answer_id=answer_id, answer=answer)

    @app.get("/schedule/line/{code}")
    def line(code: Code, as_of: Annotated[date, Query()]) -> dict[str, Any]:
        found = store.line_as_of(code, bounded(as_of))
        if found is None:
            raise HTTPException(404, f"{code} is not in force on {as_of.isoformat()}")
        return {"statement": STATEMENT, "line": found}

    @app.get("/schedule/history/{code}")
    def history(code: Code) -> dict[str, Any]:
        versions = store.history(code)
        if not versions:
            raise HTTPException(404, f"{code} is not in any release since {FIRST_DAY.isoformat()}")
        return {"statement": STATEMENT, "versions": versions}

    @app.get("/schedule/diff")
    def diff(
        before: Annotated[str, Query(pattern=RELEASE)],
        after: Annotated[str, Query(pattern=RELEASE)],
        limit: Annotated[int, Query(ge=1, le=2000)] = 500,
    ) -> dict[str, Any]:
        try:
            rows = store.diff(before, after)
        except KeyError as err:
            raise HTTPException(404, str(err)) from err
        return {"statement": STATEMENT, "changes": len(rows), "rows": rows[:limit]}

    app.include_router(router(DeskService(floor, ROOT), bounded))

    # Last, so the routes above match first.
    app.mount("/", ToolRoutes(tool_apps))
    return app
