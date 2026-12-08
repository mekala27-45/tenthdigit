"""The ledger refuses a claim it cannot back, and the committed ledger and manifest agree."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError
from tenthdigit_core.ledger import Capability
from tenthdigit_core.ledger import load as load_ledger
from tenthdigit_core.manifest import load as load_manifest
from tenthdigit_core.statements import STATEMENT, contains_statement

ROOT = Path(__file__).resolve().parents[2]


def test_a_capability_that_ran_needs_a_workflow_run() -> None:
    with pytest.raises(ValidationError, match="workflow run"):
        Capability(id="x", title="x", phase=1, status="ran", date="2026-12-08", evidence="results/x.json")


def test_a_local_only_capability_needs_a_note() -> None:
    with pytest.raises(ValidationError, match="note"):
        Capability(
            id="x", title="x", phase=1, status="local only", date="2026-12-08", evidence="results/x.json"
        )


def test_a_capability_that_is_not_built_carries_no_numbers() -> None:
    with pytest.raises(ValidationError, match="not built"):
        Capability(id="x", title="x", phase=1, status="not built", numbers={"accuracy": 0.5})


def test_the_ledger_refuses_an_evidence_file_that_does_not_exist(tmp_path: Path) -> None:
    path = tmp_path / "ledger.yaml"
    path.write_text(
        "capabilities:\n  - {id: a, title: a, phase: 1, status: local only, date: '2026-12-08', "
        "evidence: results/missing.json, note: session only}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="do not exist"):
        load_ledger(path, tmp_path)


def test_the_ledger_refuses_a_repeated_capability(tmp_path: Path) -> None:
    path = tmp_path / "ledger.yaml"
    path.write_text(
        "capabilities:\n  - {id: a, title: a, phase: 1, status: not built}\n"
        "  - {id: a, title: b, phase: 1, status: not built}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="repeats"):
        load_ledger(path)


def test_the_committed_ledger_loads_and_every_done_item_names_known_capabilities() -> None:
    import yaml

    ledger = load_ledger(ROOT / "evidence" / "ledger.yaml", ROOT)
    known = {c.id for c in ledger.capabilities}
    items = yaml.safe_load((ROOT / "evidence" / "done.yaml").read_text(encoding="utf-8"))["items"]
    unknown = sorted({cid for item in items for cid in item["needs"] if cid not in known})
    assert unknown == []
    assert [item["n"] for item in items] == list(range(1, len(items) + 1))


def test_the_manifest_holds_the_ledger_as_committed() -> None:
    ledger = load_ledger(ROOT / "evidence" / "ledger.yaml", ROOT)
    manifest = load_manifest(ROOT / "results" / "manifest.json")
    rows = manifest.tables["ledger.capabilities"].rows
    assert [(r[0], r[2]) for r in rows] == [(c.title, c.status) for c in ledger.capabilities]


def test_the_readme_opens_with_the_statement() -> None:
    first = (ROOT / "README.md").read_text(encoding="utf-8").split("\n# ")[0]
    assert contains_statement(first)
    assert STATEMENT.startswith("Tenthdigit is a personal project.")
