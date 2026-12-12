"""Record the desk's model answers as cassettes, for every hosted model whose key is set.

The desk scenarios and the red team run with recording on. A request that has a cassette replays. A
miss calls the provider within its daily budget and is written to evals/cassettes. A model with no
key is left out and stays unavailable. With no key at all nothing is called, the script names the
keys that would record, and it exits cleanly, so the workflow that runs it is never red for want of
a key. After a recording, python scripts/eval_desk.py writes the results the new cassettes give.

python scripts/record_cassettes.py                 # records, then prints what it wrote
python scripts/record_cassettes.py --pack F.tar.gz # also packs the new cassettes into one file
python scripts/record_cassettes.py --unpack F.tar.gz  # checks a packed file and adds it to evals/cassettes
"""

from __future__ import annotations

import argparse
import importlib.util
import io
import json
import os
import re
import sys
import tarfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tenthdigit_providers import registry

CASSETTES = ROOT / "evals" / "cassettes"
MODULES = {"gemini": "langchain_google_genai", "groq": "langchain_groq", "openrouter": "langchain_openai"}
MEMBER = re.compile(r"^(?P<provider>[a-z]+)/(?P<digest>[0-9a-f]{64})\.json$")
LARGEST = 2_000_000


def present(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.glob("*/*.json")} if root.exists() else set()


def keyed() -> tuple[list[str], list[str]]:
    """The hosted providers whose key is set, and the key names of the others."""
    hosted = [p for p in registry.load() if not p.is_floor]
    return [p.name for p in hosted if p.has_key()], [str(p.key_env) for p in hosted if not p.has_key()]


def missing_packages(names: list[str]) -> list[str]:
    return [MODULES[n] for n in names if n in MODULES and importlib.util.find_spec(MODULES[n]) is None]


def record() -> dict[str, Any]:
    names, unset = keyed()
    if not names:
        return {"recorded": 0, "providers": [], "unset_keys": unset, "by_provider": {}}
    lacking = missing_packages(names)
    if lacking:
        raise SystemExit(
            "the provider packages are not installed: "
            + ", ".join(lacking)
            + "; run uv sync --all-packages --all-extras"
        )
    before = present(CASSETTES)
    os.environ["TENTHDIGIT_CASSETTES"] = "record"
    from scripts import eval_desk

    found = eval_desk.results()
    new = sorted(present(CASSETTES) - before)
    by_provider: dict[str, int] = {}
    for rel in new:
        provider = rel.split("/", 1)[0]
        by_provider[provider] = by_provider.get(provider, 0) + 1
    return {
        "recorded": len(new),
        "providers": names,
        "unset_keys": unset,
        "by_provider": by_provider,
        "answered_by": found["scenarios"]["answered_by"],
        "new": new,
    }


def pack(files: list[str], target: Path, root: Path = CASSETTES) -> None:
    with tarfile.open(target, "w:gz") as tar:
        for rel in files:
            tar.add(root / rel, arcname=rel)


def check_member(name: str, body: bytes) -> str:
    """A packed cassette: a provider folder, a digest name, and a body that names the same both."""
    match = MEMBER.match(name)
    if not match:
        raise ValueError(f"{name} is not a cassette path")
    providers = {p.name for p in registry.load() if not p.is_floor}
    if match["provider"] not in providers:
        raise ValueError(f"{name} names no hosted provider")
    data = json.loads(body.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{name} is not a cassette")
    if data.get("provider") != match["provider"] or data.get("digest") != match["digest"]:
        raise ValueError(f"{name} does not hold the provider and digest its name gives")
    if not isinstance(data.get("response"), dict) or not isinstance(data.get("recorded_at"), str):
        raise ValueError(f"{name} has no response or no recording date")
    return name


def unpack(source: Path, root: Path = CASSETTES) -> list[str]:
    """Every member is checked before any is written, so a bad file adds nothing."""
    bodies: dict[str, bytes] = {}
    with tarfile.open(source, "r:gz") as tar:
        for member in tar.getmembers():
            if member.isdir():
                continue
            if not member.isfile() or member.size > LARGEST:
                raise ValueError(f"{member.name} is not a plain cassette file")
            handle = tar.extractfile(member)
            if handle is None:
                raise ValueError(f"{member.name} could not be read")
            body = handle.read()
            bodies[check_member(member.name, body)] = body
    added: list[str] = []
    for name, body in sorted(bodies.items()):
        target = root / name
        if target.exists() and target.read_bytes() == body:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
        added.append(name)
    return added


def summary(report: dict[str, Any]) -> str:
    if not report["providers"]:
        return (
            "No model key is set, so nothing was recorded. Set one of "
            + ", ".join(report["unset_keys"])
            + " as a repository secret and run this again."
        )
    out = io.StringIO()
    out.write(f"Recorded {report['recorded']} new cassettes with {', '.join(report['providers'])}.\n")
    for provider, count in sorted(report["by_provider"].items()):
        out.write(f"- {provider}: {count}\n")
    out.write(f"Scenarios answered by: {json.dumps(report['answered_by'], sort_keys=True)}\n")
    return out.getvalue().rstrip("\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pack", type=Path)
    parser.add_argument("--unpack", type=Path)
    args = parser.parse_args()
    if args.unpack:
        added = unpack(args.unpack)
        print(f"{len(added)} cassettes added to evals/cassettes")
        return 0
    report = record()
    text = summary(report)
    print(text)
    if args.pack and report["recorded"]:
        pack(report["new"], args.pack)
    step = os.environ.get("GITHUB_STEP_SUMMARY")
    if step:
        with open(step, "a", encoding="utf-8") as handle:
            handle.write(text + "\n")
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(f"recorded={report['recorded']}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
