"""The refund rules, the engine and the worked examples.

The engine tests build entries by hand and read the committed rules, which load only when every
primary quote is held in rules/refunds/sources.json. The example tests hold the engine to the twenty
worked examples, whose sums and dates scripts/eval_refunds.py writes out without the engine.
"""

from __future__ import annotations

import ast
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
import yaml
from tenthdigit_refunds import engine, rules
from tenthdigit_sim.model import Entry, EntryLine, Event, MeasureDuty, Planted

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "rules" / "refunds"
BOOK = rules.load(RULES / "rules.yaml", RULES / "sources.json")
EXAMPLES = yaml.safe_load((ROOT / "evals" / "refunds" / "examples.yaml").read_text("utf-8"))["examples"]
PLANTED = {
    p.id: p
    for p in (
        Planted.model_validate_json(x)
        for x in (ROOT / "data" / "sim" / "planted.jsonl").read_text("utf-8").splitlines()
        if x
    )
}


def measure(line: str, amount: str) -> MeasureDuty:
    return MeasureDuty(
        line=line, release="2025HTSRev30", rate="+ 10%", status="applied",
        amount=Decimal(amount), deposited=Decimal(amount),
    )  # fmt: skip


def entry(ieepa: str = "100.00", other: str = "0", **changes: object) -> Entry:
    line = EntryLine(
        product="P001",
        code="6911.10.10.00",
        origin="China",
        units=100,
        value=Decimal("1000.00"),
        base_line="6911.10.10",
        base_release="2025HTSRev30",
        base_rate="25%",
        base=Decimal("250.00"),
        measures=(measure("9903.01.24", ieepa), measure("9903.88.15", other)),
    )
    fields: dict[str, object] = {
        "number": "Z9T00000017",
        "type": "01",
        "entry_date": date(2025, 9, 2),
        "origin": "China",
        "lines": (line,),
        "liquidation_date": date(2026, 7, 20),
        **changes,
    }
    return Entry.model_validate(fields)


def test_the_page_text_joins_a_word_split_across_spans() -> None:
    raw = b"<html><title>CSMS</title><p>CAPE will a<span>ccept</span> entries</p><p>unl<b>iquidated</b></p>"
    assert rules.page_text(raw) == "CSMS CAPE will accept entries unliquidated"


def test_a_primary_quote_missing_from_its_page_stops_the_build() -> None:
    held = rules.read_rules(RULES / "rules.yaml")
    with pytest.raises(ValueError, match="not on the page"):
        rules.build(held, {s.id: ("0" * 64, "nothing here") for s in held.primary_pages()})


def test_the_rules_do_not_load_without_their_sources(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no primary refund rule loads"):
        rules.load(RULES / "rules.yaml", tmp_path / "sources.json")


def test_every_rule_is_labeled_and_every_secondary_rule_is_named_on_use() -> None:
    a = engine.assess(entry(), date(2026, 5, 1), BOOK, sued=False)
    assert a.route == "phase_1"
    assert a.secondary == ("scope.ieepa-lines", "interest.method")
    assert {r.verification for r in BOOK.by_id.values()} == {"primary", "secondary"}


def test_only_ieepa_lines_are_refundable() -> None:
    assert engine.refundable(entry("100.00", "75.00"), BOOK) == Decimal("100.00")


@pytest.mark.parametrize(
    ("changes", "rule"),
    [
        ({"type": "23"}, "reject.entry-type"),
        ({"ieepa": "0"}, "reject.no-ieepa-line"),
        ({"protest": True}, "reject.protest"),
        ({"drawback": True}, "reject.drawback"),
        ({"reconciliation": True, "reconciliation_filed": True}, "reject.reconciliation-filed"),
    ],
)
def test_each_rejection_names_its_rule_and_refunds_nothing(changes: dict[str, object], rule: str) -> None:
    a = engine.assess(entry(**changes), date(2026, 5, 1), BOOK, sued=False)
    assert (a.route, a.eligible, a.rejected, a.refundable) == ("none", False, rule, Decimal("0"))
    assert rule in a.rules


def test_phase_1_waits_for_its_opening_day() -> None:
    before = engine.assess(entry(), date(2026, 4, 19), BOOK, sued=False)
    after = engine.assess(entry(), date(2026, 4, 20), BOOK, sued=False)
    assert (before.route, after.route) == ("waiting_on_court", "phase_1")


def test_phase_1_closes_80_days_after_liquidation() -> None:
    e = entry(liquidation_date=date(2026, 5, 1))
    last = engine.assess(e, date(2026, 7, 20), BOOK, sued=False)
    gone = engine.assess(e, date(2026, 7, 21), BOOK, sued=False)
    assert (last.route, last.closes) == ("phase_1", date(2026, 7, 20))
    assert gone.route == "waiting_on_court"


def test_a_flagged_entry_waits_for_phase_2_and_never_takes_phase_1() -> None:
    e = entry(reconciliation=True)
    assert engine.assess(e, date(2026, 6, 28), BOOK, sued=False).route == "waiting_on_court"
    a = engine.assess(e, date(2026, 6, 29), BOOK, sued=False)
    assert a.route == "phase_2"
    assert "phase-1.no-reconciliation-flag" in a.rules


def test_phase_3_takes_a_finally_liquidated_entry_only_when_the_importer_sued() -> None:
    e = entry(liquidation_date=date(2026, 3, 1))
    assert engine.assess(e, date(2026, 10, 6), BOOK, sued=True).route == "phase_3"
    waits = engine.assess(e, date(2026, 10, 6), BOOK, sued=False)
    assert (waits.route, waits.closes) == ("waiting_on_court", date(2027, 9, 2))


def test_an_entry_outside_the_class_has_no_route() -> None:
    e = entry(liquidation_date=date(2026, 3, 1), origin="India")
    a = engine.assess(e, date(2026, 10, 6), BOOK, sued=False)
    assert (a.route, a.closes, a.at_risk) == ("none", None, Decimal("0"))


def test_dollars_are_at_risk_when_the_route_closes_within_the_horizon() -> None:
    e = entry(liquidation_date=date(2026, 5, 1))
    assert engine.assess(e, date(2026, 6, 1), BOOK, sued=False, horizon=60).at_risk == Decimal("100.00")
    assert engine.assess(e, date(2026, 5, 1), BOOK, sued=False, horizon=60).at_risk == Decimal("0")


def test_a_leap_day_entry_counts_its_two_years_to_february_28() -> None:
    assert engine.years_after(date(2024, 2, 29), 2) == date(2026, 2, 28)


RATES = BOOK["interest.rates"]


def test_interest_compounds_daily_at_each_quarter_rate() -> None:
    owed = engine.interest(Decimal("1000.00"), date(2026, 3, 31), date(2026, 4, 2), RATES)
    by_hand = Decimal("1000") * (1 + Decimal("0.06") / 365) * (1 + Decimal("0.05") / 365) - 1000
    assert owed == by_hand.quantize(Decimal("0.01")) == Decimal("0.30")


def test_a_non_corporation_earns_the_higher_overpayment_rate() -> None:
    corp = engine.interest(Decimal("1000.00"), date(2025, 6, 1), date(2026, 6, 1), RATES)
    other = engine.interest(Decimal("1000.00"), date(2025, 6, 1), date(2026, 6, 1), RATES, corporate=False)
    assert corp is not None and other is not None and other > corp


def test_no_interest_is_estimated_past_the_last_cited_quarter() -> None:
    assert engine.interest(Decimal("1000.00"), date(2026, 6, 1), date(2027, 1, 2), RATES) is None
    a = engine.assess(entry(), date(2027, 1, 2), BOOK, sued=False)
    assert a.interest is None and "interest.rates" in a.rules


def test_a_rejected_entry_carries_no_interest() -> None:
    a = engine.assess(entry(protest=True), date(2026, 5, 1), BOOK, sued=False)
    assert a.interest is None and "interest.rates" not in a.rules


def test_rate_periods_with_a_gap_do_not_load() -> None:
    data = RATES.model_dump()
    data["periods"] = [data["periods"][0], data["periods"][2]]
    with pytest.raises(ValueError, match="gap or overlap"):
        rules.Rule.model_validate(data)


def event(kind: str, principal: str, interest: str = "0") -> Event:
    return Event.model_validate(
        {
            "kind": kind,
            "entry": "Z9T00000017",
            "on": date(2026, 7, 1),
            "principal": principal,
            "interest": interest,
        }
    )


@pytest.mark.parametrize(
    ("events", "status", "shortfall"),
    [
        ((), "not_yet_paid", "100.00"),
        ((event("liquidation", "0"),), "not_yet_paid", "100.00"),
        ((event("rejected_payment", "100.00", "3.00"),), "rejected_payment", "100.00"),
        ((event("refund", "60.00", "1.00"),), "short", "40.00"),
        ((event("refund", "100.00"),), "missing_interest", "0"),
        ((event("refund", "100.00", "3.00"),), "paid_in_full", "0"),
        ((event("rejected_payment", "100.00"), event("refund", "100.00", "3.00")), "paid_in_full", "0"),
    ],
)
def test_reconciliation_names_each_payment_outcome(
    events: tuple[Event, ...], status: str, shortfall: str
) -> None:
    r = engine.reconcile(entry(), Decimal("100.00"), list(events), BOOK)
    assert (r.status, r.shortfall) == (status, Decimal(shortfall))


def test_the_engine_never_reads_the_simulated_world() -> None:
    folder = ROOT / "packages" / "refunds" / "src" / "tenthdigit_refunds"
    for path in folder.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text("utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else []
            module = node.module if isinstance(node, ast.ImportFrom) else None
            assert "tenthdigit_sim.world" not in names and module != "tenthdigit_sim.world", path.name
            if module == "tenthdigit_sim":
                assert "world" not in {a.name for a in node.names}, path.name


def last_number(text: str) -> Decimal:
    return Decimal(re.findall(r"\d+\.\d{2}", text)[-1])


def last_date(text: str) -> date:
    return date.fromisoformat(re.findall(r"\d{4}-\d{2}-\d{2}", text)[-1])


def test_there_are_twenty_worked_examples_all_simulated() -> None:
    assert len(EXAMPLES) == 20
    assert all(x["simulated"] is True for x in EXAMPLES)


@pytest.mark.parametrize("example", EXAMPLES, ids=[x["id"] for x in EXAMPLES])
def test_the_engine_gives_each_worked_example(example: dict[str, object]) -> None:
    p = PLANTED[str(example["id"])]
    a = engine.assess(p.entry, p.as_of, BOOK, sued=p.sued)
    if "received" in example:
        r = engine.reconcile(p.entry, p.expected_principal, list(p.events), BOOK)
        assert r.status == example["expected"]
        assert r.shortfall == last_number(str(example["shortfall"]))
        return
    assert engine.outcome(a) == example["expected"]
    if a.rejected is None:
        assert a.refundable == last_number(str(example["refundable"]))
    if "closes" in example:
        assert a.closes == last_date(str(example["closes"]))
    if "interest" in example:
        assert a.interest == last_number(str(example["interest"]).split(", from")[0])
