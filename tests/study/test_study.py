"""The study: the plan keeps the digest it was registered with unless a dated deviation names a new
one, and each estimator finds an answer planted in data made up for the test.

Every number here is simulated."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from tenthdigit_core.hashing import sha256_file
from tenthdigit_core.lock import Lock
from tenthdigit_study import census, plan, simulate
from tenthdigit_study import estimators as est

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "docs" / "study" / "plan.md"
RECORD = ROOT / "results" / "study" / "plan.json"
LOG = ROOT / "docs" / "study" / "deviations.md"
STORED = ROOT / "results" / "study" / "simulator.json"


def registered_copy(tmp_path: Path, text: str = "# a plan\n") -> tuple[Path, Path, Path]:
    p, record, log = tmp_path / "plan.md", tmp_path / "plan.json", tmp_path / "deviations.md"
    p.write_text(text, encoding="utf-8")
    record.write_text(json.dumps({"registered": "2026-12-11", "sha256": sha256_file(p)}), encoding="utf-8")
    return p, record, log


def test_the_plan_in_the_repository_matches_its_record() -> None:
    assert plan.check(PLAN, RECORD, LOG) == sha256_file(PLAN)
    assert plan.registered(RECORD)["registered"] == "2026-12-11"


def test_a_changed_plan_needs_a_dated_deviation(tmp_path: Path) -> None:
    p, record, log = registered_copy(tmp_path)
    p.write_text("# a plan, changed\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no dated deviation"):
        plan.check(p, record, log)
    log.write_text(f"## 2026-12-20 a field was renamed\n\ndigest: {sha256_file(p)}\n", encoding="utf-8")
    assert plan.check(p, record, log) == sha256_file(p)


def test_a_deviation_cannot_predate_registration(tmp_path: Path) -> None:
    p, record, log = registered_copy(tmp_path)
    p.write_text("# moved\n", encoding="utf-8")
    log.write_text(f"## 2026-12-01 earlier\n\ndigest: {sha256_file(p)}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="before the plan was registered"):
        plan.check(p, record, log)


def test_a_record_with_no_digest_is_refused(tmp_path: Path) -> None:
    record = tmp_path / "plan.json"
    record.write_text(json.dumps({"registered": "2026-12-11"}), encoding="utf-8")
    with pytest.raises(ValueError, match="no digest"):
        plan.registered(record)


def test_the_gap_is_weighted_by_value() -> None:
    unit = np.array([0, 1])
    value = np.array([100.0, 300.0])
    statutory = np.array([0.10, 0.10])
    duty = np.array([10.0, 0.0])
    # The second unit pays nothing on three quarters of the value.
    assert est.rate_gap(unit, value, duty, statutory) == pytest.approx(-0.075)


def test_the_gap_interval_holds_its_truth_on_a_simulated_set() -> None:
    rng = np.random.default_rng(3)
    data = simulate.rates(rng)
    e = est.gap(data.unit, data.value, data.duty, data.statutory, rng, 200)
    assert e.low < e.value < e.high
    assert e.holds(data.truth)


def test_the_event_study_finds_a_planted_effect_with_no_noise() -> None:
    months, units = 36, 40
    event = np.full(units, np.nan)
    event[:20] = np.arange(12, 32)[:20] % 20 + 10
    rel = np.arange(months)[None, :] - event[:, None]
    y = np.zeros((units, months)) + np.arange(units)[:, None] * 0.1 + np.arange(months)[None, :] * 0.01
    y = y + np.where(np.isnan(rel), 0.0, np.where(rel == -1, 0.15, 0.0) + np.where(rel >= 0, -0.2, 0.0))
    beta = est.coefficients(y, event)
    times = est.event_times()
    assert beta[times.index(-1)] == pytest.approx(0.15, abs=1e-9)
    assert beta[times.index(3)] == pytest.approx(-0.2, abs=1e-9)
    assert beta[times.index(-4)] == pytest.approx(0.0, abs=1e-9)


def test_the_pre_trend_test_sees_a_planted_trend() -> None:
    rng = np.random.default_rng(5)
    flat = simulate.panel(rng)
    trended = simulate.panel(rng, pre_trend=0.08)
    assert est.event_study(trended.y, trended.event, rng, 100).pre_trend_p < 0.05
    assert est.event_study(flat.y, flat.event, rng, 100).at(-1).holds(flat.truth[-1])


def test_the_placebo_drops_units_left_without_leads() -> None:
    y = np.zeros((4, 36))
    event = np.array([10.0, 20.0, np.nan, 30.0])
    kept, moved = est.placebo(y, event)
    assert kept.shape[0] == 3
    assert np.isnan(moved[1])
    assert list(moved[[0, 2]]) == [8.0, 18.0]


def test_the_two_parts_add_to_the_change() -> None:
    rng = np.random.default_rng(7)
    data = simulate.shares(rng, simulate.share_truth(lines=20_000), lines=60)
    change, within, between = est.shift_share(data.before, data.after, 0)
    assert within + between == pytest.approx(change)
    parts = est.origin_shift(data.before, data.after, 0)
    assert all(p.low <= p.value <= p.high for p in parts)


def test_the_simulator_gives_the_same_data_for_the_same_seed() -> None:
    a = simulate.panel(np.random.default_rng(11))
    b = simulate.panel(np.random.default_rng(11))
    assert np.array_equal(a.y, b.y)


def test_the_stored_simulator_run_names_the_plan_and_passes() -> None:
    stored = json.loads(STORED.read_text(encoding="utf-8"))
    assert stored["plan_sha256"] == plan.check(PLAN, RECORD, LOG)
    assert stored["simulated"] is True
    assert stored["replications"] == 100
    assert stored["passes"] is True


VARIABLES = json.dumps(
    {
        "variables": {
            name: {}
            for name in [
                "CTY_CODE",
                "CTY_NAME",
                "UNIT_QY1",
                "GEN_VAL_MO",
                "CON_VAL_MO",
                "DUT_VAL_MO",
                "CAL_DUT_MO",
                "GEN_QY1_MO",
                "I_COMMODITY",
                "COMM_LVL",
                "time",
            ]
        }
    }
).encode()


def test_the_census_request_is_bounded_and_holds_no_key() -> None:
    address = census.url("6911103850")
    assert "I_COMMODITY=6911103850" in address and "COMM_LVL=HS10" in address
    assert "key" not in address
    with pytest.raises(ValueError, match="ten digits"):
        census.url("6911*")


def test_a_renamed_field_stops_the_fetch_before_any_line(tmp_path: Path) -> None:
    renamed = VARIABLES.replace(b"CAL_DUT_MO", b"CAL_DUTY_MO")
    asked: list[str] = []

    def get(address: str) -> bytes:
        asked.append(address)
        return renamed

    lock = Lock(source=census.SOURCE, release_tag=census.RELEASE_TAG)
    with pytest.raises(ValueError, match="CAL_DUT_MO"):
        census.fetch(get, tmp_path, lock, ["6911103850"])
    assert asked == [census.VARIABLES]


def test_the_fetch_stores_each_line_and_resumes_from_the_lock(tmp_path: Path) -> None:
    table = [["CTY_CODE", "GEN_VAL_MO", "time"], ["5520", "1200", "2023-01"], ["5700", "300", "2023-01"]]

    def get(address: str) -> bytes:
        if address == census.VARIABLES:
            return VARIABLES
        return b"" if "6912" in address else json.dumps(table).encode()

    codes = ["6911103850", "6912004810"]
    lock = Lock(source=census.SOURCE, release_tag=census.RELEASE_TAG)
    lock, _ = census.fetch(get, tmp_path, lock, codes, limit=1)
    assert [e.name for e in lock.entries] == ["census-6911103850"]
    assert census.rows((tmp_path / "census-6911103850.json").read_bytes())[1]["CTY_CODE"] == "5700"
    lock, log = census.fetch(get, tmp_path, lock, codes)
    assert "1 lines held, 1 to fetch this run" in log
    assert lock.by_name()["census-6912004810"].meta["rows"] == "0"


def test_the_line_list_covers_the_six_families() -> None:
    codes = census.lines(ROOT / "data" / "study" / "lines.json")
    assert len(codes) == len(set(codes)) > 300
    assert {c[:4] for c in codes} >= {"6911", "7013", "6302", "3924", "9405", "9401"}


def test_an_answer_that_is_not_a_table_is_named() -> None:
    with pytest.raises(ValueError, match="not a table: error: unknown variable"):
        census.rows(b"error: unknown variable 'X'")


def test_a_missing_key_is_named_plainly() -> None:
    page = b'<html style="font-size: 14px;">\n<head>\n    <title>Missing Key</title>'
    with pytest.raises(ValueError, match="asks for a key"):
        census.rows(page)
