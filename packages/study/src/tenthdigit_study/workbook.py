"""The study workbook: one sheet per question, with live formulas.

Each sheet holds the sums the question rests on as inputs, in blue, and works its point figures
from them with formulas, in black, so a reader can change a sum and watch the figure move. The
intervals come from the analyses, are inputs too, and each sheet names its source in its first row.
A workbook built from the synthetic mart says so in that row and in its file name.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font
from openpyxl.worksheet.worksheet import Worksheet

from tenthdigit_study.marts import Cell, Rated, gap_input, share_input

FONT = "Arial"
INPUT = Font(name=FONT, color="0000FF")
PLAIN = Font(name=FONT)
BOLD = Font(name=FONT, bold=True)
MONEY = "$#,##0;($#,##0);-"
RATE = "0.00%;(0.00%);-"
SHARE = "0.0%;(0.0%);-"
COEF = "0.0000;(0.0000);-"


def banner(ws: Worksheet, title: str, source: str) -> None:
    ws["A1"] = title
    ws["A1"].font = BOLD
    if source == "synthetic":
        ws["A2"] = (
            "SYNTHETIC: every figure on this sheet comes from the synthetic mart, not from trade statistics."
        )
    else:
        ws["A2"] = (
            "Source: Census international trade API, monthly imports by ten digit line and origin; "
            "statutory rates from the duty engine on the stored schedule."
        )
    ws["A2"].font = PLAIN


def put(ws: Worksheet, ref: str, value: Any, fmt: str | None = None, font: Font = PLAIN) -> None:
    ws[ref] = value
    ws[ref].font = font
    if fmt:
        ws[ref].number_format = fmt


def header(ws: Worksheet, row: int, names: list[str]) -> None:
    for j, name in enumerate(names):
        cell = ws.cell(row=row, column=j + 1, value=name)
        cell.font = BOLD


def widths(ws: Worksheet, sizes: list[int]) -> None:
    for j, w in enumerate(sizes):
        ws.column_dimensions[chr(ord("A") + j)].width = w


def question_one(ws: Worksheet, cells: list[Cell], rated: Rated, result: dict[str, Any], source: str) -> None:
    banner(ws, "Question one: effective and statutory rate, weighted by dutiable value", source)
    data = gap_input(cells, rated)
    statutory_duty = data.value * data.statutory
    names = ["Family", "Dutiable value ($)", "Calculated duty ($)", "Statutory duty ($)"]
    names += ["Effective rate", "Statutory rate", "Gap", "Interval low", "Interval high", "Reading"]
    header(ws, 4, names)
    families = sorted(set(data.families))
    fam = np.array(data.families)
    row = 5
    for f in families:
        k = fam == f
        put(ws, f"A{row}", f)
        put(ws, f"B{row}", round(float(data.value[k].sum()), 2), MONEY, INPUT)
        put(ws, f"C{row}", round(float(data.duty[k].sum()), 2), MONEY, INPUT)
        put(ws, f"D{row}", round(float(statutory_duty[k].sum()), 2), MONEY, INPUT)
        stored = result["by_family"][f]
        put(ws, f"H{row}", stored["low"], RATE, INPUT)
        put(ws, f"I{row}", stored["high"], RATE, INPUT)
        put(ws, f"J{row}", stored["reading"])
        row += 1
    last = row - 1
    put(ws, f"A{row}", "All families", font=BOLD)
    for col in "BCD":
        put(ws, f"{col}{row}", f"=SUM({col}5:{col}{last})", MONEY)
    overall = result["overall"]
    put(ws, f"H{row}", overall["low"], RATE, INPUT)
    put(ws, f"I{row}", overall["high"], RATE, INPUT)
    put(ws, f"J{row}", overall["reading"])
    for r in range(5, row + 1):
        put(ws, f"E{r}", f"=IF(B{r}=0,0,C{r}/B{r})", RATE)
        put(ws, f"F{r}", f"=IF(B{r}=0,0,D{r}/B{r})", RATE)
        put(ws, f"G{r}", f"=E{r}-F{r}", RATE)
    ws[f"H{row}"].comment = Comment(f"From results/study/analyses.json: {GAP_NOTE}", "tenthdigit")
    check = row + 2
    put(ws, f"A{check}", "Gap in the analyses")
    put(ws, f"G{check}", overall["value"], RATE, INPUT)
    put(ws, f"A{check + 1}", "Sheet less analyses")
    put(ws, f"G{check + 1}", f"=ROUND(G{row}-G{check},4)", RATE)
    widths(ws, [20, 20, 20, 20, 15, 15, 12, 13, 13, 22])


GAP_NOTE = "95 percent interval from 1,000 bootstrap draws of units."


def question_two(ws: Worksheet, result: dict[str, Any], source: str) -> None:
    banner(ws, "Question two: log quantity around dated rate changes of five points or more", source)
    if "event_times" not in result:
        put(ws, "A4", result["reading"])
        return
    header(ws, 4, ["Months from the change", "Estimate", "Low", "High", "Change in quantity", "Low", "High"])
    row = 5
    for k, e in result["event_times"].items():
        put(ws, f"A{row}", int(k))
        for col, key in zip("BCD", ("value", "low", "high"), strict=True):
            put(ws, f"{col}{row}", e[key], COEF, INPUT)
        for col, src in zip("EFG", "BCD", strict=True):
            put(ws, f"{col}{row}", f"=EXP({src}{row})-1", SHARE)
        row += 1
    ws["B5"].comment = Comment(
        "From results/study/analyses.json: 95 percent interval from 500 draws.", "tenthdigit"
    )
    row += 1
    put(ws, f"A{row}", "Units")
    put(ws, f"B{row}", result["units"], "0", INPUT)
    put(ws, f"A{row + 1}", "Treated units")
    put(ws, f"B{row + 1}", result["treated"], "0", INPUT)
    put(ws, f"A{row + 2}", "Pre trend p value")
    put(ws, f"B{row + 2}", result["pre_trend_p"], "0.0000", INPUT)
    put(ws, f"A{row + 3}", "Pre trend fails at 0.05")
    put(ws, f"B{row + 3}", f'=IF(B{row + 2}<0.05,"yes","no")')
    placebo = result["placebo"]
    put(ws, f"A{row + 4}", "Placebo, one month before")
    if "value" in placebo:
        for col, key in zip("BCD", ("value", "low", "high"), strict=True):
            put(ws, f"{col}{row + 4}", placebo[key], COEF, INPUT)
    else:
        put(ws, f"B{row + 4}", placebo["reading"])
    put(ws, f"A{row + 5}", "Reading")
    put(ws, f"B{row + 5}", result["reading"])
    widths(ws, [26, 12, 12, 12, 18, 12, 12])


def question_three(ws: Worksheet, cells: list[Cell], result: dict[str, Any], source: str) -> None:
    banner(
        ws,
        "Question three: origin shares of each family, calendar 2023 against the latest twelve months",
        source,
    )
    names = ["Family", "Origin", "Value 2023 ($)", "Value latest ($)", "Share 2023", "Share latest", "Change"]
    names += ["Within", "Between", "Within plus between", "Reading"]
    header(ws, 4, names)
    row = 5
    for f in share_input(cells):
        if f.family not in result or "origins" not in result[f.family]:
            continue
        first = row
        rows = result[f.family]["origins"]
        end = first + len(rows) - 1
        by_origin = {o: j for j, o in enumerate(f.origins)}
        for r in rows:
            j = by_origin[r["origin"]]
            put(ws, f"A{row}", f.family)
            put(ws, f"B{row}", r["origin"])
            put(ws, f"C{row}", round(float(f.before[:, j].sum()), 2), MONEY, INPUT)
            put(ws, f"D{row}", round(float(f.after[:, j].sum()), 2), MONEY, INPUT)
            put(ws, f"E{row}", f"=IF(SUM(C${first}:C${end})=0,0,C{row}/SUM(C${first}:C${end}))", SHARE)
            put(ws, f"F{row}", f"=IF(SUM(D${first}:D${end})=0,0,D{row}/SUM(D${first}:D${end}))", SHARE)
            put(ws, f"G{row}", f"=F{row}-E{row}", SHARE)
            put(ws, f"H{row}", r["within"]["value"], SHARE, INPUT)
            put(ws, f"I{row}", r["between"]["value"], SHARE, INPUT)
            put(ws, f"J{row}", f"=H{row}+I{row}", SHARE)
            put(ws, f"K{row}", r["reading"])
            row += 1
    ws["H5"].comment = Comment(
        "From results/study/analyses.json, with midpoint weights. Change equals within plus between up to "
        "rounding; the intervals and the sizes at which each is given are in the analyses.",
        "tenthdigit",
    )
    widths(ws, [20, 26, 16, 16, 12, 12, 10, 10, 10, 18, 34])


def build(cells: list[Cell], rated: Rated, results: dict[str, Any], source: str) -> Workbook:
    wb = Workbook()
    q1 = wb.active
    assert q1 is not None
    q1.title = "Q1 gap"
    question_one(q1, cells, rated, results["question_one"], source)
    question_two(wb.create_sheet("Q2 timing"), results["question_two"], source)
    question_three(wb.create_sheet("Q3 origin shift"), cells, results["question_three"], source)
    return wb
