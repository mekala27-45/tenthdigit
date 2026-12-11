"""Write the study workbook: one sheet per question, with live formulas.

python scripts/study_workbook.py            # from the mart and results/study/analyses.json
python scripts/study_workbook.py --recalc   # also recalculate in LibreOffice and check the figures

With the study mart on disk it writes results/study/workbook.xlsx. With none it builds the synthetic
mart, runs the three questions on it and writes results/study/workbook-synthetic.xlsx, with every
sheet labeled synthetic. --recalc opens a copy in LibreOffice, reads the computed cells back, and
checks the sheet's gap equals the analyses and that no formula gives an error.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from openpyxl import load_workbook
from tenthdigit_study import analyses, marts, synthetic, workbook

MART = ROOT / "data" / "study" / "marts" / "cells.parquet"
STORED = ROOT / "results" / "study" / "analyses.json"
SIMULATOR = ROOT / "results" / "study" / "simulator.json"
ERRORS = ("#DIV/0!", "#NAME?", "#REF!", "#VALUE!", "#N/A", "#NUM!", "#NULL!")


def recalc(path: Path, gap: float) -> None:
    office = shutil.which("soffice") or shutil.which("libreoffice")
    if office is None:
        raise SystemExit("--recalc needs LibreOffice")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [office, "--headless", "--calc", "--convert-to", "xlsx", "--outdir", tmp, str(path)],
            check=True,
            capture_output=True,
            timeout=180,
        )
        done = load_workbook(Path(tmp) / path.name, data_only=True)
    bad = [
        f"{ws.title}!{c.coordinate}"
        for ws in done.worksheets
        for row in ws.iter_rows()
        for c in row
        if isinstance(c.value, str) and c.value in ERRORS
    ]
    if bad:
        raise SystemExit(f"formula errors: {', '.join(bad[:10])}")
    q1 = done["Q1 gap"]
    total = next(r for r in range(5, q1.max_row + 1) if q1[f"A{r}"].value == "All families")
    sheet = float(q1[f"G{total}"].value)
    if abs(sheet - gap) > 1e-4:
        raise SystemExit(f"the sheet's gap {sheet:.6f} differs from the analyses {gap:.6f}")
    print(f"recalculated: no formula errors; the sheet's gap {sheet:.4f} equals the analyses")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--recalc", action="store_true")
    args = parser.parse_args()
    if MART.exists():
        cells, rated = marts.load(MART)
        results = json.loads(STORED.read_text(encoding="utf-8"))
        source, out = "census", ROOT / "results" / "study" / "workbook.xlsx"
    else:
        cells, rated = synthetic.mart()
        simulator = json.loads(SIMULATOR.read_text(encoding="utf-8"))
        results = {
            "question_one": analyses.one(cells, rated),
            "question_two": analyses.two(cells, rated),
            "question_three": analyses.three(cells, simulator),
        }
        source, out = synthetic.LABEL, ROOT / "results" / "study" / "workbook-synthetic.xlsx"
    out.parent.mkdir(parents=True, exist_ok=True)
    workbook.build(cells, rated, results, source).save(out)
    print(f"wrote {out.relative_to(ROOT)} from the {source} mart")
    if args.recalc:
        recalc(out, results["question_one"]["overall"]["value"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
