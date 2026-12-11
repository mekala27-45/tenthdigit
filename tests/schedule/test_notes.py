"""The notes fetch reads the release in force, stores each PDF, folds its text, and resumes."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from tenthdigit_core.lock import Lock
from tenthdigit_schedule import notes

RELEASES = [
    {
        "name": "2026HTSRev24",
        "title": "Revision 24 (2026)",
        "releaseStartDate": "11/20/2026",
        "releaseEndDate": None,
    },
    {
        "name": "2026HTSRev23",
        "title": "Revision 23 (2026)",
        "releaseStartDate": "11/01/2026",
        "releaseEndDate": "11/20/2026",
    },
]


def tiny_pdf(text: str) -> bytes:
    """A one page PDF whose page draws the text, built by hand so the test needs no writer."""
    stream = f"BT /F1 10 Tf 20 100 Td ({text}) Tj ET".encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 200] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


class FakeServer:
    def __init__(self, refuse: set[str] | None = None) -> None:
        self.calls: list[str] = []
        self.refuse = refuse or set()

    def __call__(self, url: str) -> bytes:
        self.calls.append(url)
        if url == notes.RELEASE_LIST_URL:
            return json.dumps(RELEASES).encode()
        assert "release=2026HTSRev24" in url
        name = url.split("filename=")[1].replace("%20", " ")
        if name in self.refuse:
            raise RuntimeError("404 Not Found")
        return tiny_pdf(f"Notes of {name}.   1. This   chapter does not cover")


def test_fetches_every_document_for_the_release_in_force(tmp_path: Path) -> None:
    server = FakeServer()
    lock, log = notes.fetch(server, tmp_path, Lock(source=notes.SOURCE, release_tag=notes.RELEASE_TAG))
    assert log[0] == "release in force: 2026HTSRev24, from 2026-11-20"
    assert {e.name for e in lock.entries} == set(notes.DOCUMENTS)
    assert all(e.meta["release"] == "2026HTSRev24" for e in lock.entries)
    assert notes.read_text(tmp_path, "Chapter 94") == "Notes of Chapter 94. 1. This chapter does not cover"


def test_a_second_run_fetches_nothing(tmp_path: Path) -> None:
    lock, _ = notes.fetch(FakeServer(), tmp_path, Lock(source=notes.SOURCE, release_tag=notes.RELEASE_TAG))
    again = FakeServer()
    _, log = notes.fetch(again, tmp_path, lock)
    assert again.calls == [notes.RELEASE_LIST_URL]
    assert all("held for 2026HTSRev24" in line for line in log[1:])


def test_one_refused_document_does_not_stop_the_rest(tmp_path: Path) -> None:
    server = FakeServer(refuse={"General Rules of Interpretation"})
    lock, log = notes.fetch(server, tmp_path, Lock(source=notes.SOURCE, release_tag=notes.RELEASE_TAG))
    assert "General Rules of Interpretation" not in lock.by_name()
    assert len(lock.entries) == len(notes.DOCUMENTS) - 1
    assert any(line.startswith("General Rules of Interpretation: not fetched") for line in log)


def test_a_page_that_is_not_a_pdf_is_refused(tmp_path: Path) -> None:
    from datetime import date

    from tenthdigit_schedule.fetch import Release

    release = Release("2026HTSRev24", "Revision 24 (2026)", date(2026, 11, 20), None)
    with pytest.raises(ValueError, match="did not return a PDF"):
        notes.store_document(b"<html>error</html>", "Chapter 94", release, tmp_path, "https://x")


def test_chapter_99_is_its_own_source_with_one_document(tmp_path: Path) -> None:
    from tenthdigit_schedule import chapter99

    server = FakeServer()
    lock, _ = chapter99.fetch(
        server, tmp_path, Lock(source=chapter99.SOURCE, release_tag=chapter99.RELEASE_TAG)
    )
    assert [e.name for e in lock.entries] == ["Chapter 99"]
    assert sum("filename=" in url for url in server.calls) == 1
    assert chapter99.read_text(tmp_path) == "Notes of Chapter 99. 1. This chapter does not cover"
    assert chapter99.RELEASE_TAG != notes.RELEASE_TAG
