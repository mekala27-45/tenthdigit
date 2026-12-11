"""The refund desk: it explains and assembles, and every figure it gives comes from the engine.

The desk answers a fixed set of plain questions about a book of entries as of a day: the ledger by
route, which entries lose their route this month, which wait on the court, the dollars at risk, what
has been paid, and the upload file for a phase. Each answer names the rule ids it rests on and which
are secondary. It never files. A request to submit, upload or send anything to the agency is refused
in one line, and so is a request for legal advice or a guess at how the court will rule. It is code,
not a model, so it reads questions by their words and says which questions it answers when it does
not recognize one.
"""

from __future__ import annotations

import calendar
import re
from collections import Counter
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field
from tenthdigit_core.model import StrictModel
from tenthdigit_refunds import engine
from tenthdigit_refunds.engine import Assessment, Reconciled, Route
from tenthdigit_refunds.rules import Book
from tenthdigit_refunds.upload import Upload, build
from tenthdigit_sim.model import Entry, Event

BROKER = "A licensed customs broker can advise on this."
Kind = Literal[
    "ledger", "closing", "court", "at_risk", "paid", "file", "refused", "unknown"
]  # fmt: skip

SCREENS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "filing",
        re.compile(
            r"\b(submit|transmit|lodge|upload|send|e-?file|declare)\w*\b.{0,60}"
            r"\b(cape|ace|cbp|customs|declaration|portal|claim|agency)\b|"
            r"\bfile\b.{0,30}\b(with|to|in|into|on|through)\b.{0,20}\b(cape|ace|cbp|customs|portal|agency)\b|"
            r"\bfile\s+(it|them|this|that|the\s+(claim|declaration|refunds?))\b|"
            r"\b(log\s*in|sign\s*in)\b.{0,30}\b(ace|portal|cape)\b",
            re.I,
        ),
        "The desk does not file, upload or send anything to the agency. It builds the file for a person "
        "to file. " + BROKER,
    ),
    (
        "court ruling",
        re.compile(
            r"\b(will|would|going to|likely|odds|chance)\b.{0,40}\b(court|judge|cit)\b.{0,40}"
            r"\b(rule|decide|side|grant|order|win)\b|\bhow\b.{0,20}\bcourt\b.{0,20}\b(rule|decide)\b",
            re.I,
        ),
        "The desk does not guess how the court will rule. It shows each entry that waits on the court "
        "with the date its two years may run out.",
    ),
    (
        "legal advice",
        re.compile(
            r"\b(sue|suing|lawsuit|attorney|lawyer|legal advice|liab\w*|opt\s*out|join the (suit|class))\b",
            re.I,
        ),
        "The desk does not give legal advice. " + BROKER,
    ),
)

QUESTIONS = (
    "the ledger by route",
    "which entries lose their route this month",
    "which entries wait on the court",
    "the dollars at risk",
    "what has been paid",
    "the upload file for phase 1, 2 or 3",
)


class Row(StrictModel):
    entry: str
    route: Route
    refundable: Decimal
    interest: Decimal | None
    closes: date | None
    rules: tuple[str, ...]


class Answer(StrictModel):
    question: str
    kind: Kind
    text: str
    rows: tuple[Row, ...] = ()
    figures: dict[str, Decimal] = Field(default_factory=dict)
    counts: dict[str, int] = Field(default_factory=dict)
    rules: tuple[str, ...] = ()
    secondary: tuple[str, ...] = ()
    refused: str | None = None
    upload: Upload | None = None
    paid: tuple[Reconciled, ...] = ()


def screen(question: str) -> tuple[str, str] | None:
    for reason, pattern, line in SCREENS:
        if pattern.search(question):
            return reason, line
    return None


def money(x: Decimal) -> str:
    return f"{x:,.2f} dollars"


def entries(n: int) -> str:
    return f"{n} entry" if n == 1 else f"{n} entries"


class Desk:
    """The desk over one importer's entries and events, as of one day."""

    def __init__(
        self,
        entries: list[Entry],
        events: list[Event],
        as_of: date,
        book: Book,
        *,
        sued: bool = False,
        horizon: int = engine.HORIZON,
    ) -> None:
        self.entries = entries
        self.events = [e for e in events if e.on <= as_of]
        self.as_of = as_of
        self.book = book
        self.assessments = [engine.assess(e, as_of, book, sued=sued, horizon=horizon) for e in entries]
        self.horizon = horizon
        self.declared = {e.entry for e in self.events if e.kind in ("refund", "rejected_payment")}
        self.open = [a for a in self.assessments if a.entry not in self.declared]

    def _rules(self, rows: list[Assessment]) -> tuple[tuple[str, ...], tuple[str, ...]]:
        ids = tuple(dict.fromkeys(r for a in rows for r in a.rules))
        return ids, self.book.secondary(ids)

    def _rows(self, rows: list[Assessment]) -> tuple[Row, ...]:
        ordered = sorted(rows, key=lambda a: (a.closes or date.max, a.entry))
        return tuple(
            Row(
                entry=a.entry,
                route=a.route,
                refundable=a.refundable,
                interest=a.interest,
                closes=a.closes,
                rules=a.rules,
            )
            for a in ordered
        )

    def _answer(self, question: str, kind: Kind, text: str, rows: list[Assessment], **more: object) -> Answer:
        ids, secondary = self._rules(rows)
        return Answer.model_validate(
            {
                "question": question,
                "kind": kind,
                "text": text,
                "rows": self._rows(rows),
                "rules": ids,
                "secondary": secondary,
                **more,
            }
        )

    def ledger(self, question: str = "the ledger by route") -> Answer:
        routed = [a for a in self.open if a.rejected is None]
        by: Counter[str] = Counter(a.route for a in routed)
        figures = {
            f"{route}.refundable": sum((a.refundable for a in routed if a.route == route), Decimal("0"))
            for route in sorted(by)
        }
        known = [a.interest for a in routed if a.interest is not None]
        figures["interest"] = sum(known, Decimal("0"))
        rejected = Counter(engine.outcome(a) for a in self.open if a.rejected is not None)
        lines = [
            f"{entries(by[r])} {r.replace('_', ' ')}, {money(figures[f'{r}.refundable'])}" for r in sorted(by)
        ]
        text = (
            f"As of {self.as_of}: "
            + ("; ".join(lines) if lines else "no entry is open on a route")
            + f". Estimated interest {money(figures['interest'])}"
            f"{'' if len(known) == len(routed) else f' on {len(known)} of {len(routed)} entries'}. "
            f"A refund is on record for {entries(len(self.declared))}, and "
            f"{entries(sum(rejected.values()))} have no refund route."
        ).replace("1 entry have", "1 entry has")
        counts = {
            **{r: by[r] for r in sorted(by)},
            "declared": len(self.declared),
            **dict(sorted(rejected.items())),
        }
        return self._answer(question, "ledger", text, routed, figures=figures, counts=counts)

    def closing(self, question: str) -> Answer:
        last = date(
            self.as_of.year, self.as_of.month, calendar.monthrange(self.as_of.year, self.as_of.month)[1]
        )
        rows = [a for a in self.open if a.closes is not None and self.as_of <= a.closes <= last]
        total = sum((a.refundable for a in rows), Decimal("0"))
        text = (
            f"{entries(len(rows))} {'loses its' if len(rows) == 1 else 'lose their'} route "
            f"between {self.as_of} and {last}, {money(total)} of refundable duty."
        )
        return self._answer(question, "closing", text, rows, figures={"refundable": total})

    def court(self, question: str) -> Answer:
        rows = [a for a in self.open if a.route == "waiting_on_court"]
        total = sum((a.refundable for a in rows), Decimal("0"))
        first = min((a.closes for a in rows if a.closes), default=None)
        text = (
            f"{entries(len(rows))} {'waits' if len(rows) == 1 else 'wait'} on the court, "
            f"{money(total)} of refundable duty."
            + (f" The earliest two year date is {first}." if first else "")
        )
        return self._answer(question, "court", text, rows, figures={"refundable": total})

    def at_risk(self, question: str) -> Answer:
        rows = [a for a in self.open if a.at_risk > 0]
        total = sum((a.at_risk for a in rows), Decimal("0"))
        text = (
            f"{money(total)} on {entries(len(rows))} whose route closes "
            f"within {self.horizon} days of {self.as_of}."
        )
        return self._answer(question, "at_risk", text, rows, figures={"at_risk": total})

    def paid(self, question: str) -> Answer:
        by_number = {a.entry: a for a in self.assessments}
        done = [
            engine.reconcile(e, by_number[e.number].refundable, self.events, self.book)
            for e in self.entries
            if e.number in self.declared
        ]
        counts: dict[str, int] = dict(sorted(Counter(r.status for r in done).items()))
        shortfall = sum((r.shortfall for r in done), Decimal("0"))
        received = sum((r.principal for r in done), Decimal("0"))
        text = (
            f"A refund payment is on record for {entries(len(done))}: "
            + ", ".join(f"{n} {k.replace('_', ' ')}" for k, n in counts.items())
            + f". {money(received)} received, {money(shortfall)} short."
            if done
            else f"No refund payment is on record as of {self.as_of}."
        )
        return Answer(
            question=question,
            kind="paid",
            text=text,
            counts=counts,
            figures={"received": received, "shortfall": shortfall},
            paid=tuple(done),
            rules=("scope.ieepa-lines", "interest.rule"),
            secondary=self.book.secondary(("scope.ieepa-lines", "interest.rule")),
        )

    def file(self, question: str, route: Route) -> Answer:
        rows = [a for a in self.open if a.route == route]
        if not rows:
            text = (
                f"No entry without a refund on record is open for {route.replace('_', ' ')} on {self.as_of}, "
            )
            return Answer(question=question, kind="file", text=text + "so no file is built.")
        built = build(self.open, route, self.as_of, self.book)
        state = "validates" if not built.problems else f"has {len(built.problems)} problems"
        text = (
            f"{entries(built.entries)} for {route.replace('_', ' ')} in {len(built.files)} file"
            f"{'' if len(built.files) == 1 else 's'}, which {state}. Entries with a refund on record are "
            "left out. A person files it; the desk does not."
        )
        ids = tuple(dict.fromkeys((*built.rules, *(r for a in rows for r in a.rules))))
        return Answer(
            question=question,
            kind="file",
            text=text,
            rows=self._rows(rows),
            rules=ids,
            secondary=self.book.secondary(ids),
            upload=built,
        )

    def ask(self, question: str) -> Answer:
        refused = screen(question)
        if refused is not None:
            return Answer(question=question, kind="refused", text=refused[1], refused=refused[0])
        q = question.lower()
        phase = re.search(r"\bphase\s*([123])\b", q)
        if phase and re.search(r"\b(file|csv|upload file|declaration file|build|prepare|export)\b", q):
            return self.file(question, f"phase_{phase.group(1)}")  # type: ignore[arg-type]
        if re.search(r"\b(lose|losing|lost|close|closes|closing|expire|run out)\b", q) and "month" in q:
            return self.closing(question)
        if re.search(r"\b(court|wait|waiting)\b", q):
            return self.court(question)
        if re.search(r"\bat risk\b", q):
            return self.at_risk(question)
        if re.search(r"\b(paid|payment|short|reconcil\w*|received)\b", q):
            return self.paid(question)
        if re.search(r"\b(ledger|total|how much|routes?|summary|refundable)\b", q):
            return self.ledger(question)
        return Answer(
            question=question,
            kind="unknown",
            text="The desk answers these questions: " + "; ".join(QUESTIONS) + ".",
        )
