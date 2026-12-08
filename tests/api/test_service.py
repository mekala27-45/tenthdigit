"""The floor service on a tiny store: quotes, abstains, logs before it answers, and bounds its inputs."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from tenthdigit_api import app as service
from tenthdigit_api.db import answers
from tenthdigit_core.statements import STATEMENT
from tenthdigit_schedule import store
from tenthdigit_schedule.fetch import Release

ROWS = [
    {"htsno": "9403", "indent": "0", "description": "Other furniture and parts thereof:"},
    {"htsno": "", "indent": "1", "description": "Wooden furniture:"},
    {"htsno": "9403.60", "indent": "2", "description": "Other wooden furniture"},
    {"htsno": "9403.60.80", "indent": "3", "description": "Other", "general": "Free", "other": "40%"},
    {"htsno": "9403.60.80.81", "indent": "4", "description": "Dining tables"},
    {"htsno": "9403.60.80.93", "indent": "4", "description": "Bedroom furniture"},
    {"htsno": "6911", "indent": "0", "description": "Tableware of porcelain or china:"},
    {"htsno": "6911.10", "indent": "1", "description": "Tableware and kitchenware"},
    {
        "htsno": "6911.10.10",
        "indent": "2",
        "description": "Hotel or restaurant ware plates",
        "general": "25%",
    },
]


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    folder = tmp_path / "store"
    store.write(
        folder, *store.build([(Release("2026HTSBasic", "Basic", date(2026, 1, 1), None), ROWS, "a" * 64)])
    )
    monkeypatch.setenv("TENTHDIGIT_SCHEDULE_STORE", str(folder))
    monkeypatch.setenv("TENTHDIGIT_SQLITE", str(tmp_path / "answers.sqlite"))
    monkeypatch.delenv("DATABASE_URL", raising=False)
    service.shared_store.cache_clear()
    return TestClient(service.create_app())


def test_every_response_carries_the_statement(client: TestClient) -> None:
    assert client.get("/health").json()["statement"] == STATEMENT
    assert client.get("/schedule/history/9403.60.80.81").json()["statement"] == STATEMENT


def test_classify_quotes_the_lines_from_the_heading_down_with_their_release(client: TestClient) -> None:
    body = {"facts": {"what": "wooden dining table", "material": "oak"}, "as_of": "2026-06-01"}
    answer = client.post("/classify", json=body).json()["answer"]
    top = answer["candidates"][0]
    assert top["code"] == "9403608081"
    assert [q["line_id"] for q in top["lines"]] == [
        "9403@2026HTSBasic",
        "940360@2026HTSBasic",
        "94036080@2026HTSBasic",
        "9403608081@2026HTSBasic",
    ]
    assert top["general_rate"] == "Free" and top["rate_line_id"] == "94036080@2026HTSBasic"
    assert "Wooden furniture:" in top["path"]
    assert answer["precedent_index"] == "not loaded"


def test_the_floor_answers_without_abstaining_when_the_path_covers_the_product_words(
    client: TestClient,
) -> None:
    answer = client.post(
        "/classify", json={"facts": {"what": "wooden dining tables"}, "as_of": "2026-06-01"}
    ).json()
    assert answer["answer"]["abstain"] is False
    assert answer["answer"]["candidates"][0]["code"] == "9403608081"


def test_the_floor_abstains_when_the_best_line_covers_few_of_the_words(client: TestClient) -> None:
    facts = {"what": "tables", "material": "aluminium alloy", "use": "camping outdoors", "form": "folding"}
    answer = client.post("/classify", json={"facts": facts, "as_of": "2026-06-01"}).json()["answer"]
    assert answer["abstain"] is True and answer["reason"].startswith("The best match is weak")


def test_the_floor_abstains_when_nothing_matches(client: TestClient) -> None:
    answer = client.post("/classify", json={"facts": {"what": "zzqx widget"}, "as_of": "2026-06-01"}).json()[
        "answer"
    ]
    assert answer["abstain"] is True and answer["candidates"] == []
    assert answer["reason"].startswith("No line in force")


def test_an_answer_is_in_the_log_when_it_is_returned(client: TestClient, tmp_path: Path) -> None:
    response = client.post(
        "/classify", json={"facts": {"what": "porcelain plates"}, "as_of": "2026-06-01"}
    ).json()
    rows = create_engine(f"sqlite:///{tmp_path / 'answers.sqlite'}")
    with rows.connect() as conn:
        count = conn.execute(
            select(func.count()).select_from(answers).where(answers.c.id == response["answer_id"])
        )
        assert count.scalar() == 1


def test_inputs_are_bounded(client: TestClient) -> None:
    assert client.get("/schedule/line/94;drop", params={"as_of": "2026-06-01"}).status_code in (404, 422)
    assert client.get("/schedule/line/9403", params={"as_of": "2019-01-01"}).status_code == 422
    assert client.post("/classify", json={"facts": {"what": "x" * 401}}).status_code == 422
    assert client.post("/classify", json={"facts": {"what": "table", "extra": "no"}}).status_code == 422
    assert client.get("/schedule/diff", params={"before": "a;b", "after": "c"}).status_code == 422


def test_a_line_not_in_force_is_a_404_with_a_plain_message(client: TestClient) -> None:
    response = client.get("/schedule/line/9405.11", params={"as_of": "2026-06-01"})
    assert response.status_code == 404
    assert "not in force" in response.json()["detail"]


def test_both_tool_servers_answer_over_streamable_http(client: TestClient) -> None:
    headers = {"accept": "application/json, text/event-stream", "content-type": "application/json"}
    with client:
        for path, tool in (("/mcp/schedule", "line_as_of"), ("/mcp/precedents", "search_precedents")):
            body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
            response = client.post(path, json=body, headers={**headers, "mcp-method": "tools/list"})
            assert response.status_code == 200, response.text
            names = [t["name"] for t in response.json()["result"]["tools"]]
            assert tool in names
        assert client.post("/mcp/elsewhere", json={}, headers=headers).status_code == 404
