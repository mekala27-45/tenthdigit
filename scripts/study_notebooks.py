"""Write the three study notebooks, one per question, and run them.

python scripts/study_notebooks.py           # write kaggle/study/*.ipynb from the cells below
python scripts/study_notebooks.py --check   # the stored notebooks equal the cells below
python scripts/study_notebooks.py --run     # run each one and stop at the first failing cell

Each notebook reads the study mart when it is on disk and checks its figure against
results/study/analyses.json. With no mart it runs on the synthetic mart, labels every figure
synthetic, and checks the answer that mart was built with. The notebooks are stored with no output,
so the files hold only what a person wrote.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "kaggle" / "study"

SETUP = """import json
from pathlib import Path

from tenthdigit_study import analyses, marts, synthetic

ROOT = next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / "docs" / "study" / "plan.md").exists())
MART = ROOT / "data" / "study" / "marts" / "cells.parquet"
STORED = ROOT / "results" / "study" / "analyses.json"
if MART.exists():
    cells, rated = marts.load(MART)
    source = "census"
else:
    cells, rated = synthetic.mart()
    source = synthetic.LABEL
print(f"source: {source}, {len(cells)} cells")"""

INTRO = """With the study mart on disk this notebook reads the Census trade statistics and checks its
figures against results/study/analyses.json. Without it, it runs on the synthetic mart, and every
figure below is synthetic. The plan is docs/study/plan.md and its deviations are in
docs/study/deviations.md."""

NOTEBOOKS: dict[str, list[tuple[str, str]]] = {
    "q1_effective_and_statutory": [
        ("markdown", "# Question one: effective and statutory\n\n" + INTRO),
        ("code", SETUP),
        (
            "code",
            """out = analyses.one(cells, rated)
for name in ("overall", "check_consumption_weight"):
    row = out[name]
    print(f"{name}: {row['value']} ({row['low']} to {row['high']}), {row['reading']}")
for family, row in out["by_family"].items():
    print(f"{family}: {row['value']} ({row['low']} to {row['high']}), {row['reading']}")""",
        ),
        (
            "code",
            """if source == "census":
    assert out == json.loads(STORED.read_text())["question_one"], "differs from results/study/analyses.json"
else:
    assert abs(out["overall"]["value"] - synthetic.planted_gap(cells, rated)) < 1e-4
print("matches", "the stored results" if source == "census" else "the planted answer")""",
        ),
    ],
    "q2_timing": [
        ("markdown", "# Question two: timing\n\n" + INTRO),
        ("code", SETUP),
        (
            "code",
            """out = analyses.two(cells, rated)
print(f"{out['units']} units, {out['treated']} treated; {out['reading']}")
for k, row in out.get("event_times", {}).items():
    print(f"{int(k):+d}: {row['value']} ({row['low']} to {row['high']})")
print("pre trend p:", out.get("pre_trend_p"), "placebo:", out.get("placebo"))""",
        ),
        (
            "code",
            """if source == "census":
    assert out == json.loads(STORED.read_text())["question_two"], "differs from results/study/analyses.json"
else:
    assert abs(out["event_times"]["0"]["value"] + synthetic.DROP) < 0.05
    assert out["reading"] == "no measured movement ahead of the change"
print("matches", "the stored results" if source == "census" else "the planted answer")""",
        ),
    ],
    "q3_origin_shift": [
        ("markdown", "# Question three: origin shift\n\n" + INTRO),
        ("code", SETUP),
        (
            "code",
            """simulator = json.loads((ROOT / "results" / "study" / "simulator.json").read_text())
out = analyses.three(cells, simulator)
for family, block in out.items():
    print(f"{family}: {block['lines']} lines")
    for row in block.get("origins", [])[:5]:
        print("  ", row["origin"], row["within"], row["reading"])""",
        ),
        (
            "code",
            """if source == "census":
    assert out == json.loads(STORED.read_text())["question_three"], "differs from results/study/analyses.json"
else:
    assert all(out[f]["origins"][0]["reading"] == "a measured shift inside lines" for f in synthetic.FAMILIES)
print("matches", "the stored results" if source == "census" else "the planted answer")""",
        ),
    ],
}


def build(name: str) -> nbformat.NotebookNode:
    nb = nbformat.v4.new_notebook()
    nb.metadata = {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}}
    for i, (kind, source) in enumerate(NOTEBOOKS[name]):
        maker = nbformat.v4.new_markdown_cell if kind == "markdown" else nbformat.v4.new_code_cell
        nb.cells.append(maker(source, id=f"{name}-{i}"))
    return nb


def text(nb: nbformat.NotebookNode) -> str:
    return nbformat.writes(nb) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name in NOTEBOOKS:
        path = FOLDER / f"{name}.ipynb"
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != text(build(name)):
                raise SystemExit(f"{path.relative_to(ROOT)} differs from scripts/study_notebooks.py")
        elif not args.run:
            path.write_text(text(build(name)), encoding="utf-8")
        if args.run:
            nb = nbformat.read(path, as_version=4)
            NotebookClient(
                nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(FOLDER)}}
            ).execute()
            last = nb.cells[-1].outputs[-1].get("text", "").strip()
            print(f"{name}: {last}")
    if args.check:
        print(f"{len(NOTEBOOKS)} notebooks match their cells")
    return 0


if __name__ == "__main__":
    sys.exit(main())
