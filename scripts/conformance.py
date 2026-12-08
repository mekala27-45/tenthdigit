"""Protocol conformance for both tool servers: results/conformance.json.

Ported from Readback. Each server runs three ways (in memory, over stdio as a subprocess, and over
streamable HTTP inside the service run by uvicorn) and the summary records the revision, discovery,
the tool count, whether every tool has an output schema, whether two lists are byte identical,
whether lists carry their cache hint, the error for an unsupported protocol version, and whether
every transport lists the same tools. The trace context check joins in Phase 2 with tracing.

python scripts/conformance.py
"""

from __future__ import annotations

import asyncio
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import httpx
from mcp import Client, StdioServerParameters
from tenthdigit_schedule.store import Store
from tenthdigit_tools.servers import (
    PROTOCOL_REVISION,
    build_precedents_server,
    build_schedule_server,
    load_precedents,
)

STORE = Path(os.environ.get("TENTHDIGIT_SCHEDULE_STORE", str(ROOT / "data" / "stores" / "schedule")))
PRECEDENTS = Path(os.environ.get("TENTHDIGIT_PRECEDENTS", str(ROOT / "data" / "stores" / "precedents")))


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


async def in_memory(server: Any) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    out: dict[str, Any] = {}
    async with Client(server) as c:
        discover = await c.session.discover()
        out["supported_versions"] = list(discover.supported_versions)
        a = await c.list_tools(cache_mode="refresh")
        b = await c.list_tools(cache_mode="refresh")
        out["tools"] = [t.name for t in a.tools]
        out["output_schemas"] = sum(1 for t in a.tools if t.output_schema)
        out["lists_identical"] = a.model_dump_json() == b.model_dump_json()
        out["cache_hint"] = a.ttl_ms == 3_600_000 and a.cache_scope == "public"
    return out, [t.model_dump() for t in a.tools]


async def over_stdio(name: str) -> list[dict[str, Any]]:
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "tenthdigit_tools.stdio", name],
        cwd=str(ROOT),
        env=dict(os.environ),
    )
    async with Client(params) as c:
        return [t.model_dump() for t in (await c.list_tools(cache_mode="refresh")).tools]


async def over_http(base: str, path: str) -> tuple[list[dict[str, Any]], int | None]:
    async with Client(f"{base}{path}") as c:
        tools = [t.model_dump() for t in (await c.list_tools(cache_mode="refresh")).tools]
    meta = {
        "io.modelcontextprotocol/protocolVersion": "1999-01-01",
        "io.modelcontextprotocol/clientCapabilities": {},
    }
    r = httpx.post(
        f"{base}{path}",
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {"_meta": meta}},
        headers={
            "accept": "application/json, text/event-stream",
            "mcp-protocol-version": "1999-01-01",
            "mcp-method": "tools/list",
        },
    )
    code = (
        r.json().get("error", {}).get("code")
        if r.headers.get("content-type", "").startswith("application/json")
        else None
    )
    return tools, code


async def run() -> dict[str, Any]:
    servers = {
        "schedule": ("/mcp/schedule", build_schedule_server(Store(STORE))),
        "precedents": ("/mcp/precedents", build_precedents_server(load_precedents(PRECEDENTS))),
    }
    summary: dict[str, Any] = {"revision": PROTOCOL_REVISION, "servers": {}}
    memory_lists: dict[str, list[dict[str, Any]]] = {}
    for name, (_, server) in servers.items():
        out, listed = await in_memory(server)
        memory_lists[name] = listed
        out["stdio_same"] = await over_stdio(name) == listed
        summary["servers"][name] = out
    port = free_port()
    env = {**os.environ, "PORT": str(port), "TENTHDIGIT_SQLITE": str(Path(tempfile.mkdtemp()) / "c.sqlite")}
    env.pop("DATABASE_URL", None)
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "tenthdigit_api.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        base = f"http://127.0.0.1:{port}"
        for _ in range(240):
            try:
                if httpx.get(f"{base}/health", timeout=2).status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.5)
        for name, (path, _) in servers.items():
            listed, code = await over_http(base, path)
            summary["servers"][name]["http_same"] = listed == memory_lists[name]
            summary["servers"][name]["unsupported_version_error"] = code
    finally:
        proc.terminate()
        proc.wait(timeout=20)
    summary["passed"] = all(
        s["output_schemas"] == len(s["tools"])
        and s["lists_identical"]
        and s["cache_hint"]
        and s["stdio_same"]
        and s["http_same"]
        and s["unsupported_version_error"] is not None
        for s in summary["servers"].values()
    )
    summary["workflow_run"] = os.environ.get("GITHUB_RUN_ID")
    return summary


def main() -> int:
    summary = asyncio.run(run())
    out = ROOT / "results" / "conformance.json"
    out.write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
