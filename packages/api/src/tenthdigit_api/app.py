"""The service: one typed contract over the floor and the schedule store.

POST /classify      product facts and an as of date to ranked candidates, or a reason to abstain
GET  /schedule/line/{code}       one line as of a date
GET  /schedule/history/{code}    every version of one line
GET  /schedule/diff              lines added, removed or changed between two releases
GET  /health                     the statement and what the service has loaded

Every response carries the statement. Every answer from /classify is written to the answer log
before it is returned. No endpoint writes anything else, and none runs a free form query.
"""

from __future__ import annotations

import os
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any

from fastapi import FastAPI, HTTPException, Query
from fastapi import Path as PathParam
from fastapi.middleware.cors import CORSMiddleware
from pydantic import Field
from tenthdigit_core.model import StrictModel
from tenthdigit_core.statements import STATEMENT
from tenthdigit_models.floor import Floor, FloorAnswer, FloorConfig, ProductFacts
from tenthdigit_schedule.store import Store

from tenthdigit_api.db import AnswerLog, engine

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


def create_app() -> FastAPI:
    store = shared_store()
    floor = Floor(store=store, config=FloorConfig.load(ROOT / "config" / "floor.json"))
    log = AnswerLog(engine())
    app = FastAPI(title="Tenthdigit", version=VERSION, docs_url=None, redoc_url=None)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "https://tenthdigit.vercel.app"],
        allow_methods=["GET", "POST"],
        allow_headers=["content-type"],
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

    return app
