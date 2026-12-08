"""Tracks, leakage tests, the label audit and metrics on tiny fixtures."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from tenthdigit_bench import leakage, metrics, tracks
from tenthdigit_bench.audit import audit
from tenthdigit_bench.records import Precedent, normalize_text
from tenthdigit_schedule import store
from tenthdigit_schedule.fetch import Release


def p(row_id: str, description: str, code: str, split: str = "train") -> Precedent:
    return Precedent(row_id=row_id, source="fixture", split=split, description=description, code=code)  # type: ignore[arg-type]


def test_a_precedent_code_is_kept_as_digits() -> None:
    assert p("a", "oak table", "9403.60.8081").code == "9403608081"
    with pytest.raises(ValueError):
        p("a", "oak table", "94")


def test_carve_takes_the_catalog_from_eligible_rows_first_and_never_overlaps() -> None:
    train = [p(f"t{i}", f"item {i}", "9403608081" if i % 3 == 0 else "6911101000") for i in range(60)]
    a = tracks.carve(train, [], [], catalog_eligible=frozenset({"9403608081"}), dev_size=10, catalog_size=5)
    ids = [r.row_id for r in (*a.train, *a.dev, *a.catalog)]
    assert len(ids) == len(set(ids)) == 60
    assert all(r.code == "9403608081" for r in a.catalog)
    assert a.counts() == {
        "published_train": 60,
        "train": 45,
        "dev": 10,
        "catalog": 5,
        "validation": 0,
        "test": 0,
    }
    again = tracks.carve(
        train, [], [], catalog_eligible=frozenset({"9403608081"}), dev_size=10, catalog_size=5
    )
    assert again == a


def test_a_description_that_names_its_own_code_is_caught_and_stripped() -> None:
    leaky = p("a", "Wooden dining table, classified in 9403.60.80 as other wooden furniture", "9403608081")
    clean = p("b", "Wooden dining table with four legs, 9401 chairs not included", "9403608081")
    assert leakage.names_own_code(leaky)
    assert not leakage.names_own_code(clean)
    stripped = leakage.strip_own_code(leaky)
    assert not leakage.names_own_code(stripped)
    assert "9403" not in stripped.description


def test_exact_overlap_after_normalization_is_found() -> None:
    train = [p("t1", "Stainless Steel  Mixing Bowl!", "7323930080")]
    held = [
        p("v1", "stainless steel mixing bowl", "7323930080", "validation"),
        p("v2", "glass vase", "7013990000"),
    ]
    assert leakage.exact_overlap(train, held) == ["v1"]
    assert normalize_text("Café   Table.") == "cafe table"


def test_near_duplicates_are_counted_with_their_overlap() -> None:
    train = [p("t1", "round ceramic dinner plate with a blue glaze rim", "6911101000")]
    held = [
        p("v1", "round ceramic dinner plate with a blue glaze rim, boxed", "6911101000", "test"),
        p("v2", "cotton bath towel", "6302600010", "test"),
    ]
    found = leakage.near_duplicates(train, held, threshold=0.7)
    assert [(n.held_out_id, n.train_id) for n in found] == [("v1", "t1")]


def test_the_label_audit_counts_labels_in_force_on_the_date(tmp_path: Path) -> None:
    rows = [
        {"htsno": "9403", "indent": "0", "description": "Other furniture"},
        {"htsno": "9403.60.80.81", "indent": "1", "description": "Dining tables", "general": "Free"},
    ]
    later = [
        rows[0],
        {"htsno": "9403.60.80.85", "indent": "1", "description": "Other tables", "general": "Free"},
    ]
    store.write(
        tmp_path,
        *store.build(
            [
                (Release("A", "A", date(2024, 1, 1), None), rows, "a" * 64),
                (Release("B", "B", date(2025, 1, 1), None), later, "b" * 64),
            ]
        ),
    )
    labels = [
        p("t1", "dining table", "9403608081"),
        p("t2", "side table", "9403608085"),
        p("t3", "x", "1234567890"),
    ]
    result = audit(labels, store.Store(tmp_path), date(2025, 6, 1))
    assert (result.labels, result.in_store, result.valid_on_date, result.never_since_2024) == (3, 2, 1, 1)
    assert result.valid_codes == frozenset({"9403608085"})


def test_metrics_score_levels_headings_and_distance() -> None:
    preds = [
        metrics.Prediction("1", "9403608081", ("9403608081", "9403608085")),
        metrics.Prediction("2", "9403608081", ("9403608085", "9401610000")),
        metrics.Prediction("3", "6911101000", ("7013990000", "9403608081", "6911101000")),
    ]
    s = metrics.score(preds)
    assert s["exact_10"].value == pytest.approx(1 / 3)
    assert s["exact_8"].value == pytest.approx(2 / 3)
    assert s["heading_top3"].value == pytest.approx(1.0)
    assert [metrics.hierarchy_distance(x) for x in preds] == [0, 1, 5]
    assert s["exact_10"].low <= s["exact_10"].value <= s["exact_10"].high


def test_an_abstention_counts_as_wrong_overall_and_lowers_coverage() -> None:
    preds = [
        metrics.Prediction("1", "9403608081", ("9403608081",)),
        metrics.Prediction("2", "9403608081", ("9403608081",), abstained=True),
    ]
    assert metrics.score(preds)["exact_10"].value == 0.5
    assert metrics.selective(preds) == {"coverage": 0.5, "accuracy_answered": 1.0, "answered": 1.0}


def test_the_bootstrap_is_fixed_by_its_seed() -> None:
    values = [1.0, 0.0, 1.0, 1.0, 0.0]
    assert metrics.bootstrap(values) == metrics.bootstrap(values)
