"""Check Ajay's answers to the practice exercises in practice/.

Each checker reads only the answer files, the stored schedule and the committed rules, skills and
examples. None fetches anything and none solves an exercise. A checker returns the problems it found;
an empty list is a pass. Where the schedule store is not on disk, the checks that need it are skipped
and the report says so.

python scripts/check_practice.py fresh-set
python scripts/check_practice.py all
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

import yaml
from tenthdigit_bench.leakage import code_patterns
from tenthdigit_schedule.store import Store

ANSWERS = ROOT / "practice" / "answers"
STORE = ROOT / "data" / "stores" / "schedule"
SKILLS = ROOT / "skills"
SKILL_EVALS = ROOT / "evals" / "skills"
RULES = ROOT / "rules" / "refunds"
EXAMPLES = ROOT / "evals" / "refunds" / "examples.yaml"
TESTS = ROOT / "tests"

FRESH_ROWS = 40
FRESH_DAYS = 60
PRODUCTS = tuple("ABCDEFGHIJ")
WORKED = 5
CODE = re.compile(r"^\d{4}\.\d{2}\.\d{2}\.\d{2}$")
RULING = re.compile(r"^[NH]\d{6}$")
GENERAL_RULE = re.compile(r"^(1|2\([ab]\)|3\([abc]\)|4|5\([ab]\)|6)$")
MARKS = ("®", "™", "©")
SHIPPED_SKILLS = frozenset(
    {
        "apply-the-general-rules",
        "ask-for-a-missing-fact",
        "ceramic-tableware",
        "glassware",
        "home-textiles",
        "household-plastics-and-steel",
        "lamps-and-lighting",
        "read-a-schedule-note",
        "seating-and-furniture",
    }
)
SHIPPED_RULES = frozenset(
    {
        "court.class",
        "court.limitation",
        "file.layout",
        "file.rows",
        "interest.method",
        "interest.rates",
        "interest.rule",
        "phase-1.no-reconciliation-flag",
        "phase-1.opens",
        "phase-1.window",
        "phase-2.opens",
        "phase-3.opens",
        "reject.drawback",
        "reject.entry-type",
        "reject.no-ieepa-line",
        "reject.protest",
        "reject.reconciliation-filed",
        "scope.ieepa-lines",
    }
)
# The three known changes pinned in tests/schedule/test_pinned_changes.py, read on the day before and
# the day of each change.
PINNED = (
    ("9903.01.25", date(2025, 4, 3)),
    ("9903.01.25", date(2025, 4, 4)),
    ("9903.01.24", date(2025, 11, 6)),
    ("9903.01.24", date(2025, 11, 7)),
    ("9903.03.01", date(2026, 2, 24)),
    ("9903.03.01", date(2026, 2, 25)),
)


@dataclass
class Report:
    problems: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.problems


def _rows(path: Path, header: list[str], report: Report) -> list[dict[str, str]]:
    if not path.exists():
        report.problems.append(f"{path.relative_to(ROOT) if path.is_relative_to(ROOT) else path} is missing")
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != header:
            report.problems.append(f"{path.name}: the header is {reader.fieldnames}, not {header}")
            return []
        rows: list[dict[str, str]] = []
        for number, row in enumerate(reader, start=2):
            if None in row:
                report.problems.append(f"{path.name} line {number}: more fields than the header")
                continue
            rows.append({k: (v or "").strip() for k, v in row.items()})
        return rows


def _day(text: str) -> date | None:
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def fresh_set(folder: Path, store: Store | None, as_of: date) -> Report:
    report = Report()
    rows = _rows(folder / "rulings.csv", ["ruling", "date", "facts", "code"], report)
    if report.problems:
        return report
    if len(rows) != FRESH_ROWS:
        report.problems.append(f"{len(rows)} rulings, not {FRESH_ROWS}")
    seen: set[str] = set()
    earliest = as_of - timedelta(days=FRESH_DAYS)
    for i, row in enumerate(rows, start=2):
        where = f"row {i}"
        if not RULING.match(row["ruling"]):
            report.problems.append(f"{where}: {row['ruling']!r} is not a ruling number")
        if row["ruling"] in seen:
            report.problems.append(f"{where}: {row['ruling']} appears twice")
        seen.add(row["ruling"])
        day = _day(row["date"])
        if day is None:
            report.problems.append(f"{where}: {row['date']!r} is not a date")
        elif not earliest <= day <= as_of:
            report.problems.append(f"{where}: {day} is not within {FRESH_DAYS} days before {as_of}")
        facts = row["facts"]
        if not 20 <= len(facts) <= 400:
            report.problems.append(f"{where}: the facts run {len(facts)} characters, not 20 to 400")
        if any(mark in facts for mark in MARKS):
            report.problems.append(f"{where}: the facts carry a trademark sign; leave every brand out")
        if not CODE.match(row["code"]):
            report.problems.append(f"{where}: {row['code']!r} is not a dotted ten digit code")
            continue
        if any(p.search(facts) for p in code_patterns(row["code"].replace(".", ""))):
            report.problems.append(f"{where}: the facts give away their own code")
        if store is not None and day is not None and not store.is_valid(row["code"], day):
            report.problems.append(f"{where}: {row['code']} is not in force on {day}")
    if store is None:
        report.skipped.append("codes were not checked against the schedule: the store is not on disk")
    return report


def classify_by_hand(folder: Path, store: Store | None, as_of: date) -> Report:
    report = Report()
    rows = _rows(folder / "answers.csv", ["product", "code", "rule", "desk_code"], report)
    if report.problems:
        return report
    products = [r["product"] for r in rows]
    if sorted(products) != list(PRODUCTS):
        report.problems.append(f"the products are {sorted(products)}, not each of {list(PRODUCTS)} once")
    differ: list[str] = []
    for row in rows:
        where = f"product {row['product']}"
        if not CODE.match(row["code"]):
            report.problems.append(f"{where}: {row['code']!r} is not a dotted ten digit code")
        elif store is not None and not store.is_valid(row["code"], as_of):
            report.problems.append(f"{where}: {row['code']} is not in force on {as_of}")
        if not GENERAL_RULE.match(row["rule"]):
            report.problems.append(f"{where}: {row['rule']!r} is not a general rule, such as 1 or 3(a)")
        if row["desk_code"] != "abstained" and not CODE.match(row["desk_code"]):
            report.problems.append(f"{where}: the desk code {row['desk_code']!r} is not dotted or abstained")
        if row["desk_code"] != row["code"]:
            differ.append(row["product"])
    notes = folder / "differences.md"
    if differ:
        if not notes.exists():
            report.problems.append(f"differences.md is missing; the codes differ for {differ}")
        else:
            found = re.findall(r"^#+\s*(?:Product\s+([A-J])\b|([A-J])\s*$)", notes.read_text("utf-8"), re.M)
            headings = {named or alone for named, alone in found}
            missing = [p for p in differ if p not in headings]
            if missing:
                report.problems.append(f"differences.md has no section for {missing}")
    if store is None:
        report.skipped.append("codes were not checked against the schedule: the store is not on disk")
    return report


def _query(store: Store, sql: str, params: dict[str, Any]) -> list[dict[str, Any]]:
    cursor = store.db.execute(sql, params)
    names = [d[0] for d in cursor.description]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def _key(row: dict[str, Any], columns: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(str(row.get(c)) for c in columns)


def as_of_query(folder: Path, store: Store | None, cases: tuple[tuple[str, date], ...] = PINNED) -> Report:
    report = Report()
    files = {name: folder / f"{name}.sql" for name in ("as_of", "history")}
    for name, path in files.items():
        if not path.exists():
            report.problems.append(f"{name}.sql is missing")
    if report.problems:
        return report
    if store is None:
        report.skipped.append("the queries were not run: the store is not on disk")
        return report
    as_of_sql = files["as_of"].read_text("utf-8")
    history_sql = files["history"].read_text("utf-8")
    columns = ("code", "release", "valid_from", "general")
    for code, day in cases:
        digits = code.replace(".", "")
        try:
            mine = _query(store, as_of_sql, {"code": digits, "as_of": day})
        except Exception as error:
            report.problems.append(f"as_of.sql fails for {code} on {day}: {error}")
            continue
        truth = store.line_as_of(code, day)
        want = [_key(truth, columns)] if truth else []
        got = [_key(r, columns) for r in mine]
        if got != want:
            report.problems.append(f"as_of.sql for {code} on {day} gives {got}, the store gives {want}")
    for code in sorted({c for c, _ in cases}):
        try:
            mine = _query(store, history_sql, {"code": code.replace(".", "")})
        except Exception as error:
            report.problems.append(f"history.sql fails for {code}: {error}")
            continue
        columns_h = ("release", "valid_from", "general")
        got = [_key(r, columns_h) for r in mine]
        want = [_key(r, columns_h) for r in store.history(code)]
        if got != want:
            report.problems.append(f"history.sql for {code} gives {len(got)} rows that differ from the store")
    return report


def add_a_skill(skills: Path = SKILLS, evals_folder: Path = SKILL_EVALS) -> Report:
    from tenthdigit_skills import evals, ground, parse

    report = Report()
    new = [s for s in parse.read_all(skills) if s.name not in SHIPPED_SKILLS]
    if not new:
        report.problems.append("no skill beyond the nine shipped ones")
        return report
    passing = 0
    for skill in new:
        sources_path = skill.path.parent / "sources.json"
        case_path = evals_folder / f"{skill.name}.yaml"
        if not sources_path.exists() or not case_path.exists():
            report.problems.append(f"{skill.name}: sources.json or its eval is missing")
            continue
        sources = ground.read(sources_path)
        found = ground.agrees(skill, sources)
        tier = evals.rule_tier(skill, evals.read(case_path), sources)
        if found or tier.status != "passed":
            report.problems.extend(f"{skill.name}: {p}" for p in [*found, *tier.problems])
        else:
            passing += 1
    if passing:
        report.problems.clear()
    return report


def add_a_refund_rule(rules_folder: Path = RULES, tests: Path = TESTS) -> Report:
    from tenthdigit_refunds import rules

    report = Report()
    try:
        book = rules.load(rules_folder / "rules.yaml", rules_folder / "sources.json")
    except ValueError as error:
        report.problems.append(f"the rule book does not load: {error}")
        return report
    new = sorted(set(book.by_id) - SHIPPED_RULES)
    if not new:
        report.problems.append("no rule beyond the shipped ones")
        return report
    texts = [p.read_text("utf-8") for p in (tests / "refunds").rglob("test_*.py")]
    for rule_id in new:
        quoted = (f"'{rule_id}'", f'"{rule_id}"')
        if not any(q in text for text in texts for q in quoted):
            report.problems.append(f"{rule_id}: no test names it")
    return report


def _money(text: str) -> Decimal | None:
    try:
        value = Decimal(text)
    except InvalidOperation:
        return None
    return value if value.is_finite() else None


def _result(sum_text: object) -> Decimal | None:
    """The figure after the last equals sign of a worked sum, such as the interest line."""
    if not isinstance(sum_text, str):
        return None
    return _money(sum_text.split("=")[-1].split(",")[0].strip())


def worked_examples(folder: Path, examples_path: Path = EXAMPLES) -> Report:
    report = Report()
    rows = _rows(folder / "checks.csv", ["id", "refundable", "interest"], report)
    if report.problems:
        return report
    examples = {e["id"]: e for e in yaml.safe_load(examples_path.read_text("utf-8"))["examples"]}
    ids = [r["id"] for r in rows]
    if len(set(ids)) != WORKED or len(ids) != WORKED:
        report.problems.append(f"{len(set(ids))} distinct examples, not {WORKED}")
    cent = Decimal("0.01")
    for row in rows:
        example = examples.get(row["id"])
        if example is None:
            report.problems.append(f"{row['id']!r} is not a worked example")
            continue
        truth = {
            "refundable": _money(str(example.get("refundable"))),
            "interest": _result(example.get("interest")),
        }
        if any(want is None for want in truth.values()):
            report.problems.append(f"{row['id']}: this example has no interest sum, pick one that has")
            continue
        for name, want in truth.items():
            assert want is not None
            mine = _money(row[name])
            if mine is None:
                report.problems.append(f"{row['id']}: {row[name]!r} is not a figure")
            elif abs(mine - want) > cent:
                report.problems.append(f"{row['id']}: the {name} is {mine}, the example works out {want}")
    return report


def study_estimate(folder: Path) -> Report:
    import numpy as np
    from tenthdigit_study import estimators, simulate

    report = Report()
    if not (folder / "notebook.ipynb").exists():
        report.problems.append("notebook.ipynb is missing")
    path = folder / "estimate.json"
    if not path.exists():
        report.problems.append("estimate.json is missing")
        return report
    try:
        answer = json.loads(path.read_text("utf-8"))
    except json.JSONDecodeError as error:
        report.problems.append(f"estimate.json is not JSON: {error}")
        return report
    if (
        not isinstance(answer, dict)
        or not isinstance(answer.get("seed"), int)
        or isinstance(answer.get("seed"), bool)
        or answer["seed"] < 0
        or not isinstance(answer.get("gap"), int | float)
    ):
        report.problems.append('estimate.json is not {"seed": <a whole number>, "gap": <a figure>}')
        return report
    data = simulate.rates(np.random.default_rng(answer["seed"]))
    want = estimators.rate_gap(data.unit, data.value, data.duty, data.statutory)
    if round(float(answer["gap"]), 6) != round(want, 6):
        report.problems.append(f"the gap is {answer['gap']}, the estimator gives {want:.6f} for that seed")
    return report


def _store() -> Store | None:
    return Store(STORE) if (STORE / "line_versions.parquet").exists() else None


def checkers(as_of: date) -> dict[str, Callable[[], Report]]:
    return {
        "fresh-set": lambda: fresh_set(ANSWERS / "fresh-set", _store(), as_of),
        "classify-by-hand": lambda: classify_by_hand(ANSWERS / "classify-by-hand", _store(), as_of),
        "as-of-query": lambda: as_of_query(ANSWERS / "as-of-query", _store()),
        "add-a-skill": add_a_skill,
        "add-a-refund-rule": add_a_refund_rule,
        "worked-examples": lambda: worked_examples(ANSWERS / "worked-examples"),
        "study-estimate": lambda: study_estimate(ANSWERS / "study-estimate"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exercise", choices=[*checkers(date.today()), "all"])
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    args = parser.parse_args(argv)
    found = checkers(args.as_of)
    names = list(found) if args.exercise == "all" else [args.exercise]
    failed = 0
    for name in names:
        report = found[name]()
        print(f"{name}: {'passed' if report.passed else 'not yet'}")
        for problem in report.problems:
            print(f"  {problem}")
        for note in report.skipped:
            print(f"  skipped: {note}")
        failed += not report.passed
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
