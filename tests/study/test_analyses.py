"""The three questions, run end to end on a mart made up for the tests with a planted answer.

Every cell here is synthetic: no line, origin, value, quantity or rate is a trade statistic."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pytest
from tenthdigit_study import analyses, marts

ROOT = Path(__file__).resolve().parents[2]
SIMULATOR = json.loads((ROOT / "results" / "study" / "simulator.json").read_text(encoding="utf-8"))
MONTHS = [f"{y}-{m:02d}" for y in (2024, 2025) for m in range(1, 13)]


@pytest.fixture(autouse=True)
def few_draws(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(analyses, "GAP_DRAWS", 200)
    monkeypatch.setattr(analyses, "EVENT_DRAWS", 100)


def synthetic(rng: np.random.Generator) -> tuple[list[marts.Cell], dict[str, float]]:
    """Forty units. Twenty move from 10 to 20 percent in month 18 and their log quantity drops by
    0.3 from then on; twenty stay at 10 percent. Every unit pays 80 percent of its statutory rate."""
    cells, rates = [], {}
    for u in range(40):
        line, origin = f"69110000{u // 10:02d}", f"ORIGIN {u % 10}"
        treated = u % 2 == 0
        level = rng.normal(5, 1)
        for t, m in enumerate(MONTHS):
            rate = 0.20 if treated and t >= 18 else 0.10
            rates[f"{line} {origin} {m}"] = rate
            log_q = level + 0.01 * t - (0.3 if treated and t >= 18 else 0.0) + rng.normal(0, 0.05)
            value = 1000.0 * (1 + u % 3)
            cells.append(
                marts.Cell(
                    line=line,
                    family="tableware" if u < 20 else "glass",
                    origin=origin,
                    month=m,
                    general=value,
                    consumption=value,
                    dutiable=value,
                    duty=0.8 * rate * value,
                    quantity=float(np.exp(log_q)),
                    unit="NO",
                )
            )
    return cells, rates


def rated_cells(rng: np.random.Generator) -> tuple[list[marts.Cell], marts.Rated]:
    cells, rates = synthetic(rng)

    def rate(
        line: str, origin: str, day: date, value: float, q: float, unit: str
    ) -> tuple[float | None, int]:
        del value, q, unit
        return rates[f"{line} {origin} {day:%Y-%m}"], 0

    return cells, marts.statutory(cells, rate, date(2024, 1, 1))


def test_question_one_finds_the_planted_gap_under_both_weights() -> None:
    cells, rated = rated_cells(np.random.default_rng(1))
    out = analyses.question_one(
        marts.gap_input(cells, rated),
        marts.gap_input(cells, rated, weight="consumption"),
        np.random.default_rng(2),
    )
    # Every cell pays 80 percent of its rate, so the gap is minus a fifth of the value weighted rate.
    value = np.array([c.dutiable for c in cells])
    expected = -0.2 * float(np.sum(value * rated.statutory) / value.sum())
    assert out["overall"]["value"] == pytest.approx(expected, abs=1e-4)
    assert out["overall"]["reading"] == "a measured gap"
    assert out["check_consumption_weight"]["value"] == pytest.approx(expected, abs=1e-4)
    assert set(out["by_family"]) == {"glass", "tableware"}
    assert list(out["by_quarter"])[:2] == ["2024 Q1", "2024 Q2"]


def test_question_two_reads_the_drop_after_the_change_and_none_before() -> None:
    cells, rated = rated_cells(np.random.default_rng(3))
    out = analyses.question_two(marts.panel_input(cells, rated), np.random.default_rng(4))
    assert out["treated"] == 20 and out["units"] == 40
    assert out["event_times"]["0"]["value"] == pytest.approx(-0.3, abs=0.05)
    assert out["event_times"]["0"]["high"] < 0
    assert out["reading"] == "no measured movement ahead of the change"
    assert out["pre_trend_fails"] is False
    assert out["placebo"]["excludes_zero"] is False
    assert out["placebo"]["treated"] == 20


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
