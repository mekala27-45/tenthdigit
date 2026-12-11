"""The study workbook, built from the synthetic mart. Every figure in it is synthetic, and each sheet
says so in its second row."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from openpyxl import Workbook
from tenthdigit_study import analyses, synthetic, workbook

ROOT = Path(__file__).resolve().parents[2]
SIMULATOR = json.loads((ROOT / "results" / "study" / "simulator.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def built() -> tuple[Workbook, dict[str, Any]]:
    cells, rated = synthetic.mart()
    results = {
        "question_one": analyses.one(cells, rated),
        "question_two": analyses.two(cells, rated),
        "question_three": analyses.three(cells, SIMULATOR),
    }
    return workbook.build(cells, rated, results, synthetic.LABEL), results


def test_three_sheets_each_labeled_synthetic(built: tuple[Workbook, dict[str, Any]]) -> None:
    wb, _ = built
    assert wb.sheetnames == ["Q1 gap", "Q2 timing", "Q3 origin shift"]
    for ws in wb.worksheets:
        assert ws["A2"].value.startswith("SYNTHETIC")


def test_the_point_figures_are_formulas_on_the_sums(built: tuple[Workbook, dict[str, Any]]) -> None:
    wb, results = built
    q1 = wb["Q1 gap"]
    assert q1["A7"].value == "All families"
    assert q1["B7"].value == "=SUM(B5:B6)"
    assert q1["G7"].value == "=E7-F7"
    assert q1["G9"].value == results["question_one"]["overall"]["value"]
    assert q1["G10"].value == "=ROUND(G7-G9,4)"
    q2 = wb["Q2 timing"]
    assert q2["E5"].value == "=EXP(B5)-1"
    q3 = wb["Q3 origin shift"]
    assert q3["E5"].value == "=IF(SUM(C$5:C$6)=0,0,C5/SUM(C$5:C$6))"
    assert q3["G5"].value == "=F5-E5"
    assert q3["J5"].value == "=H5+I5"


def test_a_workbook_from_trade_statistics_names_its_source(built: tuple[Workbook, dict[str, Any]]) -> None:
    _, results = built
    cells, rated = synthetic.mart()
    wb = workbook.build(cells, rated, results, "census")
    assert wb["Q1 gap"]["A2"].value.startswith("Source: Census")
