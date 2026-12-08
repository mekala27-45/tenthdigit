"""The BM25 index, the HSCodeComp adapter and the Phase 1 baselines on tiny fixtures."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from tenthdigit_bench.records import Precedent
from tenthdigit_models.baselines import NearestPrecedents, ScheduleSearch, TfidfLinear, most_common
from tenthdigit_precedents.adapters import hscodecomp
from tenthdigit_precedents.bm25 import BM25, tokens
from tenthdigit_schedule import store
from tenthdigit_schedule.fetch import Release


def p(i: int, description: str, code: str) -> Precedent:
    return Precedent(row_id=f"t{i}", source="fixture", split="train", description=description, code=code)


TRAIN = [
    p(0, "wooden dining table oak", "9403608081"),
    p(1, "oak wooden side table", "9403608081"),
    p(2, "porcelain dinner plate", "6911101000"),
    p(3, "porcelain mug for coffee", "6911101000"),
    p(4, "stainless steel mixing bowl", "7323930080"),
    p(5, "steel kitchen bowl set", "7323930080"),
]


def test_bm25_ranks_the_document_that_shares_the_rare_word_first() -> None:
    index = BM25(["oak dining table", "steel bowl", "porcelain plate"])
    assert index.top("an oak chair", 2)[0][0] == 0
    assert index.top("nothing in common", 3) == []
    assert "the" not in tokens("the table")


def test_nearest_precedents_rank_codes_without_repeats() -> None:
    ranked = NearestPrecedents(TRAIN).rank("oak table", 3)
    assert ranked[0] == "9403608081"
    assert len(ranked) == len(set(ranked))


def test_most_common_returns_codes_by_frequency() -> None:
    assert most_common(TRAIN, 2) == ["9403608081", "6911101000"]


def test_tfidf_linear_learns_the_obvious_split() -> None:
    model = TfidfLinear(TRAIN * 3)
    assert model.rank("porcelain plate", 1) == ["6911101000"]


def test_schedule_search_indexes_only_declarable_lines_outside_chapter_99(tmp_path: Path) -> None:
    rows = [
        {"htsno": "9403", "indent": "0", "description": "Other furniture and parts thereof:"},
        {"htsno": "9403.60.80", "indent": "1", "description": "Other wooden furniture", "general": "Free"},
        {"htsno": "9403.60.80.81", "indent": "2", "description": "Dining tables"},
        {"htsno": "9403.60.80.93", "indent": "2", "description": "Other"},
        {
            "htsno": "6911.10.10",
            "indent": "1",
            "description": "Porcelain hotel or restaurant ware",
            "general": "25%",
        },
        {
            "htsno": "9903.01.25",
            "indent": "0",
            "description": "Articles the product of any country",
            "general": "+10%",
        },
    ]
    store.write(tmp_path, *store.build([(Release("R", "R", date(2026, 1, 1), None), rows, "a" * 64)]))
    search = ScheduleSearch(store.Store(tmp_path), date(2026, 6, 1))
    assert sorted(search.codes) == ["69111010", "9403608081", "9403608093"]
    assert search.rank("wooden dining table", 1) == ["9403608081"]


def test_the_hscodecomp_adapter_drops_brand_and_place_and_keeps_goods_facts() -> None:
    row = {
        "product_name": "Green dragon pendant",
        "product_attributes": json.dumps(
            {"Brand Name": "ACME", "Material": "Metal", "Origin": "Mainland China", "Metals Type": "Copper"}
        ),
        "cate_lv1_desc": "Jewelry & Accessories",
        "cate_lv2_desc": "Fashion Jewelry",
        "cate_lv3_desc": "Fashion Jewelry",
        "hs_code": 7117199000,
        "question": "Given product information, output a 10-digit HSCode",
    }
    [precedent] = hscodecomp([row])
    assert precedent.code == "7117199000"
    assert "ACME" not in precedent.description and "Mainland" not in precedent.description
    assert "Material: Metal" in precedent.description and "Metals Type: Copper" in precedent.description
    assert precedent.description.endswith("Jewelry & Accessories > Fashion Jewelry")
    assert "HSCode" not in precedent.description
