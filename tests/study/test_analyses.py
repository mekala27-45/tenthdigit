"""The three questions, run end to end on a mart made up for the tests with a planted answer.

Every cell here is synthetic: no line, origin, value, quantity or rate is a trade statistic."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from tenthdigit_study import analyses, marts, synthetic

ROOT = Path(__file__).resolve().parents[2]
SIMULATOR = json.loads((ROOT / "results" / "study" / "simulator.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def few_draws(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(analyses, "GAP_DRAWS", 200)
    monkeypatch.setattr(analyses, "EVENT_DRAWS", 100)


def test_question_one_finds_the_planted_gap_under_both_weights() -> None:
    cells, rated = synthetic.mart(1)
    out = analyses.question_one(
        marts.gap_input(cells, rated),
        marts.gap_input(cells, rated, weight="consumption"),
        np.random.default_rng(2),
    )
    expected = synthetic.planted_gap(cells, rated)
    assert out["overall"]["value"] == pytest.approx(expected, abs=1e-4)
    assert out["overall"]["reading"] == "a measured gap"
    assert out["check_consumption_weight"]["value"] == pytest.approx(expected, abs=1e-4)
    assert set(out["by_family"]) == {"glass", "tableware"}
    assert list(out["by_quarter"])[:2] == ["2024 Q1", "2024 Q2"]
    assert out["dropped"] == {"no statutory rate": 1920}


def test_question_two_reads_the_drop_after_the_change_and_none_before() -> None:
    cells, rated = synthetic.mart(3)
    out = analyses.question_two(marts.panel_input(cells, rated), np.random.default_rng(4))
    assert out["treated"] == 80 and out["units"] == 160
    assert out["event_times"]["0"]["value"] == pytest.approx(-0.3, abs=0.05)
    assert out["event_times"]["0"]["high"] < 0
    assert out["reading"] == "no measured movement ahead of the change"
    assert out["pre_trend_fails"] is False
    assert out["placebo"]["excludes_zero"] is False
    assert out["placebo"]["treated"] == 80


def test_question_two_gives_no_figure_without_a_comparison() -> None:
    panel = marts.PanelInput(
        y=np.zeros((2, 24)),
        event=np.array([12.0, 13.0]),
        units=(("a", "b"), ("c", "d")),
        months=(),
        dropped={},
    )  # type: ignore[arg-type]
    out = analyses.question_two(panel, np.random.default_rng(0))
    assert out["reading"].startswith("no estimate")
    assert "event_times" not in out


def family(lines: int) -> marts.FamilyShares:
    rng = np.random.default_rng(lines)
    before = rng.uniform(1, 10, size=(lines, 3))
    after = before.copy()
    after[:, 0] *= 0.5
    return marts.FamilyShares("f", tuple(f"{i:010d}" for i in range(lines)), ("A", "B", "C"), before, after)


def test_question_three_gives_intervals_only_where_the_simulator_shows_cover() -> None:
    assert analyses.interval_sizes(SIMULATOR) == {"change": 35, "within": 35, "between": 60}
    small = analyses.question_three([family(40)], SIMULATOR)["f"]
    (a, *_) = small["origins"]
    assert a["origin"] == "A"
    assert "low" in a["within"] and "low" not in a["between"]
    assert "from 60 lines" in a["between"]["reason"]
    assert a["reading"] == "a measured shift inside lines"
    assert a["change"]["value"] == pytest.approx(a["within"]["value"] + a["between"]["value"], abs=2e-4)
    tiny = analyses.question_three([family(20)], SIMULATOR)["f"]["origins"][0]
    assert tiny["reading"] == "no reading: the within part has no interval at this size"
    big = analyses.question_three([family(80)], SIMULATOR)["f"]["origins"][0]
    assert "low" in big["between"]


def test_question_three_reads_the_planted_shift_inside_lines_on_the_synthetic_mart() -> None:
    cells, _ = synthetic.mart(5)
    out = analyses.three(cells, SIMULATOR)
    for family in synthetic.FAMILIES:
        a, b = out[family]["origins"]
        assert out[family]["lines"] == synthetic.LINES
        assert a["within"]["high"] < 0 and a["reading"] == "a measured shift inside lines"
        assert b["within"]["value"] == pytest.approx(-a["within"]["value"])
        assert "low" not in a["between"]
