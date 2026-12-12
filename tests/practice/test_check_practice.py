"""The practice checkers pass a right answer and name what is wrong in a wrong one.

Every answer here is written for the test, on the small store of tests/schedule or on synthetic rows.
None is an answer to the real exercises.
"""

from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path

import numpy as np
import yaml
from tenthdigit_study import estimators, simulate

from scripts import check_practice as cp
from tests.schedule.test_store import built

AS_OF = date(2025, 2, 15)


def write(path: Path, header: list[str], rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        out = csv.writer(handle)
        out.writerow(header)
        out.writerows(rows)


def fresh_rows(n: int) -> list[list[str]]:
    return [
        [f"N{100000 + i}", "2025-02-01", "A dining table of solid wood, for household use.", "9403.60.80.81"]
        for i in range(n)
    ]


def test_a_full_fresh_set_passes_on_the_store(tmp_path: Path) -> None:
    store = built(tmp_path / "store")
    write(tmp_path / "rulings.csv", ["ruling", "date", "facts", "code"], fresh_rows(cp.FRESH_ROWS))
    assert cp.fresh_set(tmp_path, store, AS_OF).passed


def test_a_fresh_set_that_leaks_its_code_or_runs_short_is_refused(tmp_path: Path) -> None:
    rows = fresh_rows(cp.FRESH_ROWS - 1)
    rows[0][2] = "Dining table classified in 9403.60.80, of solid wood."
    rows[1][1] = "2024-01-01"
    write(tmp_path / "rulings.csv", ["ruling", "date", "facts", "code"], rows)
    report = cp.fresh_set(tmp_path, None, AS_OF)
    text = " ".join(report.problems)
    assert "39 rulings" in text
    assert "give away their own code" in text
    assert "not within" in text
    assert report.skipped


def test_a_code_out_of_force_is_refused(tmp_path: Path) -> None:
    store = built(tmp_path / "store")
    rows = fresh_rows(cp.FRESH_ROWS)
    rows[0][3] = "9403.70.40.00"
    write(tmp_path / "rulings.csv", ["ruling", "date", "facts", "code"], rows)
    assert any("not in force" in p for p in cp.fresh_set(tmp_path, store, AS_OF).problems)


def test_classify_by_hand_wants_a_section_for_every_difference(tmp_path: Path) -> None:
    rows = [[p, "9403.60.80.81", "1", "9403.60.80.81"] for p in cp.PRODUCTS]
    rows[2][3] = "abstained"
    write(tmp_path / "answers.csv", ["product", "code", "rule", "desk_code"], rows)
    report = cp.classify_by_hand(tmp_path, None, AS_OF)
    assert any("differences.md is missing" in p for p in report.problems)
    (tmp_path / "differences.md").write_text("# Product C\n\nThe desk abstained on the material.\n")
    assert cp.classify_by_hand(tmp_path, None, AS_OF).passed


def test_a_general_rule_that_does_not_exist_is_refused(tmp_path: Path) -> None:
    rows = [[p, "9403.60.80.81", "7", "9403.60.80.81"] for p in cp.PRODUCTS]
    write(tmp_path / "answers.csv", ["product", "code", "rule", "desk_code"], rows)
    assert any("not a general rule" in p for p in cp.classify_by_hand(tmp_path, None, AS_OF).problems)


def test_the_as_of_query_is_compared_row_by_row_with_the_store(tmp_path: Path) -> None:
    store = built(tmp_path / "store")
    cases = (("9403.60.80.81", date(2025, 1, 15)), ("9403.60.80.81", date(2025, 2, 15)))
    folder = tmp_path / "answers"
    folder.mkdir()
    (folder / "as_of.sql").write_text(
        "SELECT code, release, valid_from, general FROM line_versions WHERE code = $code "
        "AND valid_from <= $as_of AND (valid_to IS NULL OR valid_to > $as_of)"
    )
    (folder / "history.sql").write_text(
        "SELECT release, valid_from, general FROM line_versions WHERE code = $code ORDER BY from_seq"
    )
    assert cp.as_of_query(folder, store, cases).passed
    (folder / "as_of.sql").write_text(
        "SELECT code, release, valid_from, general FROM line_versions WHERE code = $code "
        "AND valid_from <= $as_of"
    )
    report = cp.as_of_query(folder, store, cases)
    assert any("as_of.sql for 9403.60.80.81 on 2025-02-15" in p for p in report.problems)


def test_no_new_skill_or_rule_is_not_yet_a_pass() -> None:
    assert not cp.add_a_skill().passed
    assert not cp.add_a_refund_rule().passed


def test_worked_examples_pass_within_a_cent_and_name_a_wrong_figure(tmp_path: Path) -> None:
    examples = yaml.safe_load(cp.EXAMPLES.read_text("utf-8"))["examples"][: cp.WORKED]
    rows = [[e["id"], str(e["refundable"]), str(cp._result(e["interest"]))] for e in examples]
    write(tmp_path / "checks.csv", ["id", "refundable", "interest"], rows)
    assert cp.worked_examples(tmp_path).passed
    rows[0][2] = "0.00"
    write(tmp_path / "checks.csv", ["id", "refundable", "interest"], rows)
    assert any("the interest is 0.00" in p for p in cp.worked_examples(tmp_path).problems)


def test_the_study_estimate_must_match_the_estimator_for_its_seed(tmp_path: Path) -> None:
    data = simulate.rates(np.random.default_rng(7))
    want = estimators.rate_gap(data.unit, data.value, data.duty, data.statutory)
    (tmp_path / "notebook.ipynb").write_text("{}")
    (tmp_path / "estimate.json").write_text(json.dumps({"seed": 7, "gap": want}))
    assert cp.study_estimate(tmp_path).passed
    (tmp_path / "estimate.json").write_text(json.dumps({"seed": 7, "gap": want + 0.01}))
    assert not cp.study_estimate(tmp_path).passed


def test_the_shipped_answer_folders_hold_only_headers() -> None:
    for name in ("fresh-set/rulings.csv", "classify-by-hand/answers.csv", "worked-examples/checks.csv"):
        lines = (cp.ANSWERS / name).read_text("utf-8").splitlines()
        assert len(lines) == 1, name


def test_a_heading_that_only_starts_with_the_letter_is_not_a_section(tmp_path: Path) -> None:
    rows = [[p, "9403.60.80.81", "1", "9403.60.80.81"] for p in cp.PRODUCTS]
    rows[0][3] = "abstained"
    write(tmp_path / "answers.csv", ["product", "code", "rule", "desk_code"], rows)
    (tmp_path / "differences.md").write_text("# A note on method\n\nI read the notes first.\n")
    assert any("no section for ['A']" in p for p in cp.classify_by_hand(tmp_path, None, AS_OF).problems)


def test_a_row_with_an_extra_field_is_named_not_a_crash(tmp_path: Path) -> None:
    write(tmp_path / "checks.csv", ["id", "refundable", "interest"], [["phase_1-01", "1.00", "2.00", "x"]])
    assert any("more fields than the header" in p for p in cp.worked_examples(tmp_path).problems)


def test_worked_examples_refuse_an_example_with_no_interest_and_a_figure_that_is_not_finite(
    tmp_path: Path,
) -> None:
    rows = [["rejected_entry_type-01", "67261.57", "0"], ["phase_1-01", "NaN", "Infinity"]]
    write(tmp_path / "checks.csv", ["id", "refundable", "interest"], rows)
    text = " ".join(cp.worked_examples(tmp_path).problems)
    assert "has no interest sum" in text
    assert "'NaN' is not a figure" in text
    assert "'Infinity' is not a figure" in text


def test_a_malformed_study_estimate_is_named_not_a_crash(tmp_path: Path) -> None:
    (tmp_path / "notebook.ipynb").write_text("{}")
    for text in (
        "{not json",
        "[7, 0.1]",
        json.dumps({"seed": -1, "gap": 0.1}),
        json.dumps({"seed": True, "gap": 0}),
    ):
        (tmp_path / "estimate.json").write_text(text)
        assert not cp.study_estimate(tmp_path).passed, text
