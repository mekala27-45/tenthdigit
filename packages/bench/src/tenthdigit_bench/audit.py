"""The label audit.

For every label in a track, the releases since 2024 in which its code exists, and whether it is in
force on the as of date. Accuracy is reported twice: on all labels, and on labels in force today.
The served system only proposes codes valid on the as of date, so a label that left the schedule is
one it cannot get right, and the second figure is the one a user of the desk would see.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from tenthdigit_schedule.store import Store

from tenthdigit_bench.records import Precedent


@dataclass(frozen=True)
class LabelAudit:
    as_of: date
    labels: int
    in_store: int
    valid_on_date: int
    never_since_2024: int
    valid_codes: frozenset[str]

    def share_valid(self) -> float:
        return self.valid_on_date / self.labels if self.labels else 0.0


def audit(rows: Sequence[Precedent], store: Store, as_of: date) -> LabelAudit:
    codes = sorted({r.code for r in rows})
    presence = store.code_presence(codes, as_of)
    valid = frozenset(c for c, p in presence.items() if p["valid_on_date"])
    return LabelAudit(
        as_of=as_of,
        labels=len(codes),
        in_store=len(presence),
        valid_on_date=len(valid),
        never_since_2024=len(codes) - len(presence),
        valid_codes=valid,
    )
