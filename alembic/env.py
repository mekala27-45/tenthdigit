"""Migrations for the Postgres answer log, decisions, queues and budgets. Run by the deploy workflow."""

from __future__ import annotations

from sqlalchemy import text
from tenthdigit_api.db import SCHEMA, database_url, engine

from alembic import context

connectable = engine(database_url())
with connectable.connect() as connection:
    connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}"))
    connection.commit()
    context.configure(connection=connection, version_table_schema=SCHEMA)
    with context.begin_transaction():
        context.run_migrations()
