"""The page number gate: a number on a built page must come from the data the pages read."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import check_page_numbers


def _site(root: Path, body: str) -> Path:
    data = root / "web" / "public" / "data"
    data.mkdir(parents=True)
    manifest = {
        "as_of": "2026-12-08",
        "values": {
            "share": {"value": 0.1899, "fmt": "pct1"},
            "rows": {"value": 113316, "fmt": "int"},
        },
        "tables": {"items": {"columns": ["Item"], "formats": ["int"], "rows": [[29]]}},
    }
    (data / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (data / "hero.json").write_text(json.dumps({"code": "9403.60.80.40"}), encoding="utf-8")
    page = root / "web" / "out" / "index.html"
    page.parent.mkdir(parents=True)
    page.write_text(f"<html><body>{body}</body></html>", encoding="utf-8")
    return page


def test_page_number_gate_passes_numbers_from_the_manifest_and_store(tmp_path: Path) -> None:
    page = _site(tmp_path, "<p>19.0% of 113,316 lines; item 29; heading 9403, line 60</p>")
    assert check_page_numbers.check(tmp_path, [page]) == 1


def test_page_number_gate_catches_a_typed_figure(tmp_path: Path) -> None:
    page = _site(tmp_path, "<p>accuracy 87.5%</p>")
    with pytest.raises(ValueError, match=r"87\.5"):
        check_page_numbers.check(tmp_path, [page])


def test_page_number_gate_ignores_scripts_and_markup(tmp_path: Path) -> None:
    page = _site(tmp_path, '<div class="w-123"><script>var x = 4242;</script>19.0%</div>')
    assert check_page_numbers.check(tmp_path, [page]) == 1


def test_page_number_gate_formats_like_the_web_app() -> None:
    assert check_page_numbers.format_value(0.1899, "pct1") == "19.0%"
    assert check_page_numbers.format_value(113316, "int") == "113,316"
    assert check_page_numbers.format_value(0.0949, "float3") == "0.095"
    assert check_page_numbers.format_value(None, "int") == "not applicable"
