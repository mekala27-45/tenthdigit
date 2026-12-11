"""The desk behind the service: start a case, answer its question, approve it, and read its views.

POST /desk/cases                  start a case; returns the turn and its typed views
POST /desk/cases/{case_id}/resume answer a question, or approve or decline a paused decision
GET  /desk/cases/{case_id}        the views for where the case stands now

A role switch stands in for sign in: every call names a role. Anyone may start a case or answer a
question about the product. Only a compliance manager may approve or decline. Checkpoints go to a
SQLite file, so a paused case resumes after the service restarts; the house precedents go to a JSON
file beside it. The reasoner is the floor until a model key exists.
"""

from __future__ import annotations

import os
import sqlite3
import tempfile
import threading
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Annotated, Any, Literal, get_args

from fastapi import APIRouter, HTTPException
from fastapi import Path as PathParam
from langgraph.checkpoint.sqlite import SqliteSaver
from pydantic import Field
from tenthdigit_core.model import StrictModel
from tenthdigit_core.statements import STATEMENT
from tenthdigit_desk.graph import Approval, Desk, DeskConfig, Turn, resume, start
from tenthdigit_desk.memory import Memory
from tenthdigit_desk.views import APPROVER_ROLE, ROLES, views_for
from tenthdigit_models.floor import Floor, ProductFacts
from tenthdigit_skills.catalog import Catalog

CASE = r"^[a-z0-9][a-z0-9-]{2,39}$"
Role = Literal["buyer", "compliance manager", "finance analyst"]
CaseId = Annotated[str, PathParam(pattern=CASE)]
if get_args(Role) != ROLES:
    raise AssertionError("the roles here and in the views differ")


class StartRequest(StrictModel):
    case_id: str = Field(pattern=CASE)
    role: Role
    facts: ProductFacts
    as_of: date
    request: str = Field(default="", max_length=600)


class FactAnswer(StrictModel):
    what: str = Field(default="", max_length=200)
    material: str = Field(default="", max_length=200)
    use: str = Field(default="", max_length=200)
    composition: str = Field(default="", max_length=200)
    form: str = Field(default="", max_length=200)


class ResumeRequest(StrictModel):
    role: Role
    facts: FactAnswer | None = None
    approval: Approval | None = None


class DeskResponse(StrictModel):
    statement: str
    case_id: str
    paused: bool
    pause_kind: str | None
    status: str | None
    views: list[dict[str, Any]]
    dropped: list[str]
    events: list[str]


def desk_db() -> Path:
    default = Path(tempfile.gettempdir()) / "tenthdigit-desk.sqlite"
    return Path(os.environ.get("TENTHDIGIT_DESK_DB", str(default)))


class DeskService:
    def __init__(self, floor: Floor, root: Path) -> None:
        path = desk_db()
        path.parent.mkdir(parents=True, exist_ok=True)
        self.desk = Desk(
            floor=floor,
            catalog=Catalog(root / "skills", root / "results" / "skills" / "evals.json"),
            config=DeskConfig.load(root / "config" / "desk.json"),
            memory=Memory(path.with_suffix(".memory.json")),
        )
        self.saver = SqliteSaver(sqlite3.connect(str(path), check_same_thread=False))
        self.graph = self.desk.graph(self.saver)
        self.lock = threading.Lock()

    def values(self, case_id: str) -> dict[str, Any]:
        snapshot = self.graph.get_state({"configurable": {"thread_id": case_id}})
        return dict(snapshot.values or {})

    def pause(self, case_id: str) -> dict[str, Any] | None:
        snapshot = self.graph.get_state({"configurable": {"thread_id": case_id}})
        for task in snapshot.tasks:
            for paused in task.interrupts:
                return dict(paused.value)
        return None

    def respond(self, turn: Turn) -> DeskResponse:
        values = self.values(turn.case_id)
        views, dropped = views_for(turn, values, self.desk.floor.store.history)
        record = turn.record or {}
        return DeskResponse(
            statement=STATEMENT,
            case_id=turn.case_id,
            paused=turn.paused,
            pause_kind=str(turn.pause.get("kind")) if turn.paused and turn.pause else None,
            status=record.get("status"),
            views=views,
            dropped=dropped,
            events=list(values.get("events", [])),
        )

    def start(self, body: StartRequest) -> DeskResponse:
        with self.lock:
            if self.values(body.case_id):
                raise HTTPException(409, f"case {body.case_id} already exists")
            turn = start(self.graph, body.case_id, body.facts, body.as_of, request=body.request)
            return self.respond(turn)

    def resume(self, case_id: str, body: ResumeRequest) -> DeskResponse:
        with self.lock:
            if not self.values(case_id):
                raise HTTPException(404, f"no case {case_id}")
            pause = self.pause(case_id)
            if pause is None:
                raise HTTPException(409, f"case {case_id} is not waiting on anyone")
            if pause.get("kind") == "approval":
                if body.role != APPROVER_ROLE:
                    raise HTTPException(403, "only a compliance manager approves or declines a decision")
                if body.approval is None or body.facts is not None:
                    raise HTTPException(422, "this case waits on an approval")
                value = body.approval.model_dump()
            else:
                if body.facts is None or body.approval is not None:
                    raise HTTPException(422, "this case waits on an answer about the product")
                value = body.facts.model_dump()
            return self.respond(resume(self.graph, case_id, value))

    def current(self, case_id: str) -> DeskResponse:
        values = self.values(case_id)
        if not values:
            raise HTTPException(404, f"no case {case_id}")
        pause = self.pause(case_id)
        turn = Turn(
            case_id=case_id,
            paused=pause is not None,
            pause=pause,
            record=None if pause is not None else values.get("record"),
            events=list(values.get("events", [])),
        )
        return self.respond(turn)


def router(service: DeskService, bounded: Callable[[date], date]) -> APIRouter:
    routes = APIRouter(prefix="/desk")

    @routes.post("/cases", status_code=201)
    def start_case(body: StartRequest) -> DeskResponse:
        bounded(body.as_of)
        return service.start(body)

    @routes.post("/cases/{case_id}/resume")
    def resume_case(case_id: CaseId, body: ResumeRequest) -> DeskResponse:
        return service.resume(case_id, body)

    @routes.get("/cases/{case_id}")
    def read_case(case_id: CaseId) -> DeskResponse:
        return service.current(case_id)

    return routes
