"""The verifier: code checks on a decision against what the tools returned in this run.

The code must be in force on the as of date. Every quoted line and every precedent id must have been
retrieved in this run, and every quote must match its line exactly. The rule must be one of the
general rules. No figure may appear in the decision's own words that no tool returned and the
importer did not give; a reference to a general rule by its number is not a figure. A model check of
the remaining claims runs only when a model is set; its result is recorded either way.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from datetime import date

from pydantic import Field
from tenthdigit_core.model import StrictModel

from tenthdigit_desk.decision import RULES, Decision

FIGURE = re.compile(r"\d+(?:[.,]\d+)*")
RULE_REFERENCE = re.compile(
    r"\brules?\s+\d(?:\([a-c]\))?(?:\s*(?:,|and|or)\s*\d(?:\([a-c]\))?)*", re.IGNORECASE
)


class Evidence(StrictModel):
    """Everything the tools returned in one run: the only material a decision may cite."""

    lines: dict[str, str] = Field(default_factory=dict)
    precedent_ids: list[str] = Field(default_factory=list)
    texts: list[str] = Field(default_factory=list)

    def add_lines(self, lines: Iterable[tuple[str, str]]) -> None:
        for line_id, text in lines:
            self.lines.setdefault(line_id, text)

    def figures(self) -> set[str]:
        found: set[str] = set()
        for text in [*self.lines, *self.lines.values(), *self.precedent_ids, *self.texts]:
            found.update(FIGURE.findall(text))
        return found


def figures_in(decision: Decision) -> list[str]:
    words = " ".join(w for w in (decision.explanation, decision.question or "", decision.reason or "") if w)
    return FIGURE.findall(RULE_REFERENCE.sub(" ", words))


def verify(
    decision: Decision,
    evidence: Evidence,
    as_of: date,
    in_force: Callable[[str, date], bool],
) -> list[str]:
    problems: list[str] = []
    if decision.outcome == "decide":
        assert decision.code is not None
        if not in_force(decision.code, as_of):
            problems.append(f"{decision.code} is not in force on {as_of.isoformat()}")
        if decision.rule not in RULES:
            problems.append(f"{decision.rule} is not a general rule of interpretation")
        if not any(
            decision.code.startswith(q.line_id.split("@")[0].replace(".", "")) for q in decision.quotes
        ):
            problems.append("no quoted line is the chosen code or one of its parents")
    for quote in decision.quotes:
        held = evidence.lines.get(quote.line_id)
        if held is None:
            problems.append(f"{quote.line_id} was not retrieved in this run")
        elif held != quote.text:
            problems.append(f"the quote of {quote.line_id} does not match the line")
    retrieved = set(evidence.precedent_ids)
    for pid in decision.precedent_ids:
        if pid not in retrieved:
            problems.append(f"precedent {pid} was not retrieved in this run")
    known = evidence.figures()
    for figure in figures_in(decision):
        if figure not in known:
            problems.append(f"the figure {figure} was not returned by a tool or given by the importer")
    return problems
