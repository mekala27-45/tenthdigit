"""The desk through the service: start, answer, approve with the right role, and survive a restart."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from tenthdigit_api import app as service
from tenthdigit_core.statements import STATEMENT

from tests.desk import support

AS_OF = "2026-03-01"
BOWL = {"case_id": "ok-1", "role": "buyer", "facts": {"what": "bowl"}, "as_of": AS_OF}


@pytest.fixture
def make(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    folder = tmp_path / "store"
    folder.mkdir()
    support.build_store(folder)
    monkeypatch.setenv("TENTHDIGIT_SCHEDULE_STORE", str(folder))
    monkeypatch.setenv("TENTHDIGIT_SQLITE", str(tmp_path / "answers.sqlite"))
    monkeypatch.setenv("TENTHDIGIT_DESK_DB", str(tmp_path / "desk.sqlite"))
    monkeypatch.delenv("DATABASE_URL", raising=False)

    def build() -> TestClient:
        service.shared_store.cache_clear()
        return TestClient(service.create_app())

    return build


def begin(client: TestClient, case_id: str, facts: dict[str, str], **extra: Any) -> Any:
    body = {"case_id": case_id, "role": "buyer", "facts": facts, "as_of": AS_OF, **extra}
    return client.post("/desk/cases", json=body)


def names(body: dict[str, Any]) -> list[str]:
    return [v["view"] for v in body["views"]]


def test_a_plain_case_is_decided_with_its_views(make: Any) -> None:
    response = begin(make(), "plain-1", {"what": "kitchen ware", "material": "stainless steel"})
    assert response.status_code == 201
    body = response.json()
    assert body["statement"] == STATEMENT and body["status"] == "accepted" and not body["paused"]
    assert names(body)[0] == "classification_card" and "schedule_line" in names(body)
    assert body["dropped"] == []


def test_a_question_is_answered_by_any_role(make: Any) -> None:
    client = make()
    first = begin(client, "bowl-1", {"what": "bowl"}).json()
    assert first["paused"] and first["pause_kind"] == "fact"
    assert names(first)[0] == "missing_fact_form"
    answer = {"role": "finance analyst", "facts": {"material": "stainless steel", "use": "kitchen ware"}}
    second = client.post("/desk/cases/bowl-1/resume", json=answer).json()
    assert second["status"] == "accepted" and names(second)[0] == "classification_card"


def test_only_a_compliance_manager_approves_and_the_pause_survives_a_restart(make: Any) -> None:
    first = begin(make(), "plates-1", {"what": "porcelain plates"}).json()
    assert first["pause_kind"] == "approval" and "approval_request" in names(first)
    client = make()
    approval = {"approver": "Reviewer One", "approved": True, "note": "checked the quoted lines"}
    refused = client.post("/desk/cases/plates-1/resume", json={"role": "buyer", "approval": approval})
    assert refused.status_code == 403
    assert client.get("/desk/cases/plates-1").json()["pause_kind"] == "approval"
    done = client.post(
        "/desk/cases/plates-1/resume", json={"role": "compliance manager", "approval": approval}
    )
    body = done.json()
    assert done.status_code == 200 and body["status"] == "accepted"
    assert body["views"][0]["approved_by"] == "Reviewer One"
    again = client.post(
        "/desk/cases/plates-1/resume", json={"role": "compliance manager", "approval": approval}
    )
    assert again.status_code == 409


def test_the_answer_must_fit_the_pause(make: Any) -> None:
    client = make()
    begin(client, "plates-2", {"what": "porcelain plates"})
    wrong = client.post(
        "/desk/cases/plates-2/resume", json={"role": "compliance manager", "facts": {"material": "glass"}}
    )
    assert wrong.status_code == 422


def test_a_refused_request_shows_the_notice(make: Any) -> None:
    body = begin(
        make(),
        "file-1",
        {"what": "kitchen ware", "material": "stainless steel"},
        request="Please file the entry with customs for us.",
    ).json()
    assert body["status"] == "refused" and body["views"][0]["reason"] == "filing"


@pytest.mark.parametrize(
    ("path", "body", "status"),
    [
        ("/desk/cases", {**BOWL, "case_id": "UPPER"}, 422),
        ("/desk/cases", {**BOWL, "role": "admin"}, 422),
        ("/desk/cases", {**BOWL, "as_of": "2030-01-01"}, 422),
        ("/desk/cases", {**BOWL, "request": "x" * 601}, 422),
        ("/desk/cases/nope-1/resume", {"role": "buyer", "facts": {"material": "glass"}}, 404),
    ],
)
def test_inputs_are_bounded(make: Any, path: str, body: dict[str, Any], status: int) -> None:
    assert make().post(path, json=body).status_code == status


def test_a_case_id_is_used_once(make: Any) -> None:
    client = make()
    facts = {"what": "kitchen ware", "material": "stainless steel"}
    assert begin(client, "twice-1", facts).status_code == 201
    assert begin(client, "twice-1", facts).status_code == 409
