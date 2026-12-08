"""The answer log. Every answer is written here before it is returned.

Postgres when DATABASE_URL is set (Neon in production, with migrations from alembic/); a SQLite file
otherwise, for development and tests. Only the record step writes; nothing reads the log back into
an answer.
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import JSON, Column, DateTime, MetaData, String, Table, create_engine, insert, select
from sqlalchemy.engine import Engine

SCHEMA = "tenthdigit"
metadata = MetaData()

answers = Table(
    "answers",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("route", String(40), nullable=False),
    Column("as_of", String(10), nullable=False),
    Column("request", JSON, nullable=False),
    Column("response", JSON, nullable=False),
)


def database_url() -> str:
    url = os.environ.get("DATABASE_URL", "").strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]
    if url:
        return url
    path = Path(os.environ.get("TENTHDIGIT_SQLITE", "data/cache/answers.sqlite"))
    path.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{path}"


def engine(url: str | None = None) -> Engine:
    target = url or database_url()
    if target.startswith("postgresql"):
        return create_engine(target, pool_pre_ping=True, connect_args={"options": f"-csearch_path={SCHEMA}"})
    made = create_engine(target)
    metadata.create_all(made)
    return made


class AnswerLog:
    def __init__(self, bind: Engine) -> None:
        self.bind = bind

    def write(self, route: str, as_of: str, request: dict[str, Any], response: dict[str, Any]) -> str:
        answer_id = str(uuid.uuid4())
        row = {
            "id": answer_id,
            "created_at": datetime.now(UTC),
            "route": route,
            "as_of": as_of,
            "request": json.loads(json.dumps(request, default=str)),
            "response": json.loads(json.dumps(response, default=str)),
        }
        with self.bind.begin() as conn:
            conn.execute(insert(answers).values(**row))
        return answer_id

    def get(self, answer_id: str) -> dict[str, Any] | None:
        with self.bind.connect() as conn:
            found = conn.execute(select(answers).where(answers.c.id == answer_id)).mappings().first()
        return dict(found) if found else None
