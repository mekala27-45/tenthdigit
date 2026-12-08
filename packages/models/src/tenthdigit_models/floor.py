"""The floor: ranked candidates with quoted schedule lines and precedents, or a reason to abstain.

It calls no model. Candidates come from schedule search and, when the precedent index is loaded,
from the nearest precedents, and only codes in force on the as of date are kept. Each candidate
carries the schedule lines from its heading down to it, quoted exactly as stored with the release
that holds them, and the ids of the precedents that point to it.

A schedule match scores by its BM25 rank against the best match, times the share of the product's
words that the line's description path contains, so a line that matches one word of five scores
low however it ranks. With the precedent index loaded, schedule and precedents each weigh one half.

The floor abstains when it has no candidate, when its top score is under the threshold, or when the
top two candidates sit under different headings and are too close to call. The threshold and margin
are fixed in config/floor.json; until Track A validation exists they are the values recorded there
with the reason, and they are reset on validation when it does.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from pydantic import Field
from tenthdigit_core.model import StrictModel
from tenthdigit_precedents.bm25 import tokens
from tenthdigit_schedule.store import Store

from tenthdigit_models.baselines import NearestPrecedents, ScheduleSearch


class ProductFacts(StrictModel):
    what: str = Field(min_length=2, max_length=400)
    material: str = Field(default="", max_length=200)
    use: str = Field(default="", max_length=200)
    composition: str = Field(default="", max_length=200)
    form: str = Field(default="", max_length=200)
    origin: str = Field(default="", max_length=80)

    def text(self) -> str:
        parts = [self.what, self.material, self.use, self.composition, self.form]
        return ". ".join(p.strip() for p in parts if p.strip())


class QuotedLine(StrictModel):
    line_id: str
    code: str
    display: str
    text: str
    release: str
    valid_from: date


class Candidate(StrictModel):
    code: str
    display: str
    score: float
    general_rate: str
    rate_line_id: str | None
    lines: list[QuotedLine]
    path: list[str]
    precedent_ids: list[str]


class FloorAnswer(StrictModel):
    as_of: date
    candidates: list[Candidate]
    abstain: bool
    reason: str | None
    precedent_index: str


@dataclass(frozen=True)
class FloorConfig:
    threshold: float
    margin: float
    k: int = 5

    @classmethod
    def load(cls, path: Path) -> FloorConfig:
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(threshold=float(data["threshold"]), margin=float(data["margin"]), k=int(data.get("k", 5)))


@dataclass
class Floor:
    store: Store
    config: FloorConfig
    precedents: NearestPrecedents | None = None
    _search: dict[date, ScheduleSearch] = field(default_factory=dict)

    def search(self, as_of: date) -> ScheduleSearch:
        if as_of not in self._search:
            self._search[as_of] = ScheduleSearch(self.store, as_of)
        return self._search[as_of]

    def quote(self, code: str, as_of: date) -> list[QuotedLine]:
        """The numbered lines from the heading down to the code, as stored on the as of date."""
        out: list[QuotedLine] = []
        for length in (4, 6, 8, 10):
            if length > len(code):
                break
            line = self.store.line_as_of(code[:length], as_of)
            if line is None:
                continue
            out.append(
                QuotedLine(
                    line_id=f"{line['code']}@{line['release']}",
                    code=line["code"],
                    display=line["display"],
                    text=line["description"],
                    release=line["release"],
                    valid_from=line["valid_from"],
                )
            )
        return out

    def rate_line(self, code: str, as_of: date) -> tuple[str, str | None]:
        """The general rate that applies, read from the line itself or the nearest parent that states one."""
        for length in (10, 8, 6, 4):
            if length > len(code):
                continue
            line = self.store.line_as_of(code[:length], as_of)
            if line is not None and line["general"]:
                return str(line["general"]), f"{line['code']}@{line['release']}"
        return "", None

    def classify(self, facts: ProductFacts, as_of: date) -> FloorAnswer:
        text = facts.text()
        words = set(tokens(text))
        scores: dict[str, float] = {}
        search = self.search(as_of)
        sched = search.index.top(text, self.config.k * 4)
        top_sched = sched[0][1] if sched else 0.0
        weight = 0.5 if self.precedents is not None else 1.0
        for i, s in sched:
            code = search.codes[i]
            covered = len(words & set(tokens(search.paths[i]))) / len(words) if words else 0.0
            scores[code] = scores.get(code, 0.0) + weight * (s / top_sched) * covered
        evidence: dict[str, list[str]] = {}
        if self.precedents is not None:
            neighbours = self.precedents.neighbours(text, self.config.k * 4)
            top_prec = neighbours[0][1] if neighbours else 0.0
            for p, s in neighbours:
                if not self.store.is_valid(p.code, as_of):
                    continue
                evidence.setdefault(p.code, []).append(p.row_id)
                scores[p.code] = scores.get(p.code, 0.0) + 0.5 * s / top_prec / len(evidence[p.code])
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[: self.config.k]
        candidates = []
        for code, score in ranked:
            line = self.store.line_as_of(code, as_of)
            if line is None:
                continue
            rate, rate_id = self.rate_line(code, as_of)
            candidates.append(
                Candidate(
                    code=code,
                    display=line["display"],
                    score=round(score, 4),
                    general_rate=rate,
                    rate_line_id=rate_id,
                    lines=self.quote(code, as_of),
                    path=json.loads(line["path"]),
                    precedent_ids=evidence.get(code, [])[:5],
                )
            )
        reason = self._abstain_reason(candidates)
        return FloorAnswer(
            as_of=as_of,
            candidates=candidates,
            abstain=reason is not None,
            reason=reason,
            precedent_index="loaded" if self.precedents is not None else "not loaded",
        )

    def _abstain_reason(self, candidates: list[Candidate]) -> str | None:
        if not candidates:
            return "No line in force on this date matches the facts given."
        if candidates[0].score < self.config.threshold:
            return "The best match is weak. Please describe what the product is, its material and its use."
        if len(candidates) > 1:
            first, second = candidates[0], candidates[1]
            if first.code[:4] != second.code[:4] and first.score - second.score < self.config.margin:
                return (
                    f"Two headings are close: {first.display[:4]} and {second.display[:4]}. "
                    "A deciding fact is missing, such as the material or the main use."
                )
        return None


def answer_payload(answer: FloorAnswer) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(answer.model_dump_json())
    return data
