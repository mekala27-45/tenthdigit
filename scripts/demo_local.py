"""Run the whole product on one machine, with no account and no key, for the demo and for CI.

The service runs on SQLite for its answer log and desk checkpoints, and the static site is built with
the service address, so the workbench sends each case to the live desk instead of replaying recorded
turns. With no model key the desk answers through the floor, which is the control in every
comparison, and pauses where it is unsure.

python scripts/demo_local.py            serve on ports 8000 and 3000 until stopped
python scripts/demo_local.py --check    start both, walk one case and stop; CI runs this
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
STATEMENT = "Tenthdigit is a personal project"
FACTS = {"what": "wooden dining table", "material": "oak", "use": "household"}
AS_OF = "2026-12-01"


def call(url: str, body: dict[str, Any] | None = None, timeout: float = 30) -> Any:
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, headers={"content-type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())


def wait(url: str, seconds: float = 90) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            with urllib.request.urlopen(url, timeout=5):
                return
        except (urllib.error.URLError, ConnectionError):
            time.sleep(1)
    raise RuntimeError(f"{url} did not answer within {seconds:.0f} seconds")


def build_site(service: str) -> None:
    env = {**os.environ, "NEXT_PUBLIC_TENTHDIGIT_SERVICE": service}
    subprocess.run(["npm", "run", "build"], cwd=WEB, env=env, check=True)


def start_service(port: int, folder: Path) -> subprocess.Popen[bytes]:
    env = {
        **os.environ,
        "TENTHDIGIT_SQLITE": str(folder / "answers.sqlite"),
        "TENTHDIGIT_DESK_DB": str(folder / "desk.sqlite"),
    }
    env.pop("DATABASE_URL", None)
    command = [sys.executable, "-m", "uvicorn", "tenthdigit_api.main:app", "--port", str(port)]
    return subprocess.Popen(command, cwd=ROOT, env=env)


def start_site(port: int) -> http.server.ThreadingHTTPServer:
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(WEB / "out"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def walk(service: str, site: str) -> dict[str, Any]:
    """One case through the live desk, and the pages the video opens."""
    health = call(f"{service}/health")
    classify = call(f"{service}/classify", {"facts": FACTS, "as_of": AS_OF})
    case_id = f"demo-{int(time.time())}"
    start = {"case_id": case_id, "role": "buyer", "facts": FACTS, "as_of": AS_OF, "request": ""}
    turn = call(f"{service}/desk/cases", start)
    first = turn
    if turn["paused"] and turn["pause_kind"] == "approval":
        approval = {"approver": "Compliance manager", "approved": True, "note": "Demo approval."}
        turn = call(
            f"{service}/desk/cases/{case_id}/resume", {"role": "compliance manager", "approval": approval}
        )
    again = call(f"{service}/desk/cases/{case_id}")
    pages: dict[str, bool] = {}
    for page in ("", "desk/", "watch/", "refunds/", "lab/"):
        with urllib.request.urlopen(f"{site}/{page}", timeout=10) as response:
            pages[page or "home"] = STATEMENT in response.read().decode("utf-8")
    report = {
        "service_status": health["status"],
        "releases": health["releases"],
        "classify_top": (classify["answer"]["candidates"] or [{}])[0].get("display"),
        "classify_logged": bool(classify.get("answer_id")),
        "desk_case": case_id,
        "desk_first_pause": first["pause_kind"] if first["paused"] else None,
        "desk_first_views": [v.get("view") for v in first["views"]],
        "desk_after_approval_paused": turn["paused"],
        "desk_status": turn["status"],
        "desk_case_read_back": again["case_id"] == case_id,
        "pages_with_statement": pages,
    }
    problems = [name for name, ok in pages.items() if not ok]
    if health["status"] != "ok" or not report["classify_logged"] or not first["views"] or problems:
        raise RuntimeError(f"the local demo failed: {json.dumps(report, indent=1)}")
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--service-port", type=int, default=8000)
    parser.add_argument("--site-port", type=int, default=3000)
    parser.add_argument("--no-build", action="store_true", help="serve web/out as it is")
    args = parser.parse_args()
    service = f"http://localhost:{args.service_port}"
    site = f"http://localhost:{args.site_port}"
    if not args.no_build:
        build_site(service)
    with tempfile.TemporaryDirectory() as folder:
        process = start_service(args.service_port, Path(folder))
        server = start_site(args.site_port)
        try:
            wait(f"{service}/health")
            if args.check:
                print(json.dumps(walk(service, site), indent=1))
                return 0
            print(f"service on {service}, site on {site}; open {site}/desk/ and press Ctrl+C to stop")
            process.wait()
            return process.returncode
        except KeyboardInterrupt:
            return 0
        finally:
            server.shutdown()
            process.terminate()
            process.wait(timeout=20)


if __name__ == "__main__":
    sys.exit(main())
