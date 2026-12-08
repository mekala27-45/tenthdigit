"""Call the floor service on the real store with three products and record what it answered.

Two products the schedule describes plainly and one it does not. The record shows the top
candidate, its quoted line ids, whether it abstained and why, and that the answer was logged.

python scripts/floor_smoke.py
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient

PRODUCTS = [
    {"what": "dining table", "material": "wood", "use": "household furniture"},
    {"what": "plates and bowls", "material": "porcelain", "use": "tableware for the household"},
    {"what": "zzqx gadget"},
]


def main() -> int:
    os.environ.setdefault("TENTHDIGIT_SQLITE", str(Path(tempfile.mkdtemp()) / "smoke.sqlite"))
    os.environ.pop("DATABASE_URL", None)
    from tenthdigit_api.app import create_app
    from tenthdigit_core.statements import STATEMENT

    client = TestClient(create_app())
    rows = []
    for facts in PRODUCTS:
        body = client.post("/classify", json={"facts": facts, "as_of": "2026-12-01"}).json()
        answer = body["answer"]
        top = answer["candidates"][0] if answer["candidates"] else None
        rows.append(
            {
                "facts": facts,
                "statement_present": body["statement"] == STATEMENT,
                "answer_logged": bool(body["answer_id"]),
                "abstain": answer["abstain"],
                "reason": answer["reason"],
                "top_code": top["display"] if top else None,
                "top_lines": [q["line_id"] for q in top["lines"]] if top else [],
                "top_rate": top["general_rate"] if top else None,
                "candidates": len(answer["candidates"]),
                "precedent_index": answer["precedent_index"],
            }
        )
    out = {"workflow_run": os.environ.get("GITHUB_RUN_ID"), "as_of": "2026-12-01", "answers": rows}
    target = ROOT / "results" / "service" / "floor.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))
    ok = all(r["statement_present"] and r["answer_logged"] for r in rows) and rows[-1]["abstain"]
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
