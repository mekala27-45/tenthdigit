"""The recording script: with no key it calls nothing and exits cleanly; a packed recording is checked
before any file of it reaches evals/cassettes."""

from __future__ import annotations

import io
import json
import tarfile
from pathlib import Path

import pytest
from tenthdigit_providers import registry

from scripts import eval_desk, record_cassettes

DIGEST = "a" * 64


def no_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    for p in registry.load():
        if p.key_env:
            monkeypatch.delenv(p.key_env, raising=False)


def cassette(provider: str = "groq", digest: str = DIGEST) -> bytes:
    body = {
        "provider": provider,
        "digest": digest,
        "model_requested": "m",
        "model_reported": "m",
        "prompt_hash": "desk-v1",
        "recorded_at": "2026-12-12",
        "response": {"structured": None, "raw": None, "parsing_error": None},
    }
    return json.dumps(body).encode()


def packed(path: Path, members: dict[str, bytes]) -> Path:
    with tarfile.open(path, "w:gz") as tar:
        for name, body in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(body)
            tar.addfile(info, io.BytesIO(body))
    return path


def test_with_no_key_nothing_is_called_and_the_keys_are_named(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    no_keys(monkeypatch)
    out = tmp_path / "out.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out))
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    monkeypatch.setattr(record_cassettes, "CASSETTES", tmp_path / "cassettes")
    monkeypatch.setattr("sys.argv", ["record_cassettes.py"])
    assert record_cassettes.main() == 0
    said = capsys.readouterr().out
    assert "nothing was recorded" in said and "GROQ_API_KEY" in said
    assert out.read_text() == "recorded=0\n"
    assert not (tmp_path / "cassettes").exists()


def test_while_recording_a_model_with_no_key_is_left_out(monkeypatch: pytest.MonkeyPatch) -> None:
    no_keys(monkeypatch)
    monkeypatch.setenv("TENTHDIGIT_CASSETTES", "replay")
    assert len(eval_desk.hosted(eval_desk.Ledger.memory())) == 3
    monkeypatch.setenv("TENTHDIGIT_CASSETTES", "record")
    assert eval_desk.hosted(eval_desk.Ledger.memory()) == []
    monkeypatch.setenv("GROQ_API_KEY", "set-for-the-test")
    assert [r.name for r in eval_desk.hosted(eval_desk.Ledger.memory())] == ["groq"]


def test_a_good_pack_is_added_once(tmp_path: Path) -> None:
    source = packed(tmp_path / "p.tar.gz", {f"groq/{DIGEST}.json": cassette()})
    root = tmp_path / "cassettes"
    assert record_cassettes.unpack(source, root) == [f"groq/{DIGEST}.json"]
    assert record_cassettes.unpack(source, root) == []


@pytest.mark.parametrize(
    "members",
    [
        {f"../groq/{DIGEST}.json": cassette()},
        {f"groq/{DIGEST}.txt": cassette()},
        {f"floor/{DIGEST}.json": cassette("floor")},
        {f"groq/{'b' * 64}.json": cassette()},
        {f"gemini/{DIGEST}.json": cassette("groq")},
        {f"groq/{DIGEST}.json": b"[]"},
        {f"groq/{DIGEST}.json": cassette(), f"groq/{'c' * 64}.json": cassette(digest="d" * 64)},
    ],
)
def test_a_bad_pack_adds_nothing(tmp_path: Path, members: dict[str, bytes]) -> None:
    source = packed(tmp_path / "p.tar.gz", members)
    root = tmp_path / "cassettes"
    with pytest.raises(ValueError):
        record_cassettes.unpack(source, root)
    assert not root.exists()


def test_a_link_in_a_pack_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "p.tar.gz"
    with tarfile.open(path, "w:gz") as tar:
        info = tarfile.TarInfo(f"groq/{DIGEST}.json")
        info.type = tarfile.SYMTYPE
        info.linkname = "/etc/passwd"
        tar.addfile(info)
    with pytest.raises(ValueError):
        record_cassettes.unpack(path, tmp_path / "cassettes")


def test_pack_then_unpack_round_trips(tmp_path: Path) -> None:
    src = tmp_path / "src"
    (src / "groq").mkdir(parents=True)
    (src / "groq" / f"{DIGEST}.json").write_bytes(cassette())
    target = tmp_path / "p.tar.gz"
    record_cassettes.pack([f"groq/{DIGEST}.json"], target, src)
    assert record_cassettes.unpack(target, tmp_path / "dst") == [f"groq/{DIGEST}.json"]
    assert (tmp_path / "dst" / "groq" / f"{DIGEST}.json").read_bytes() == cassette()
