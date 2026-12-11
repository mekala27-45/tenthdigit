"""Records of the simulated importer. Every record carries simulated=True and nothing here is real."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field
from tenthdigit_core.model import StrictModel
from tenthdigit_duty.scope import Fact

IMPORTER = "Larkfield Home Supply"
Status = Literal["applied", "depends", "not applied"]
Outcome = Literal[
    "phase_1",
    "phase_2",
    "phase_3",
    "waiting_on_court",
    "rejected_entry_type",
    "rejected_no_ieepa_line",
    "rejected_open_protest",
    "rejected_drawback",
    "rejected_reconciliation_filed",
    "paid_in_full",
    "short",
    "missing_interest",
    "rejected_payment",
    "not_yet_paid",
]
ROUTES: tuple[Outcome, ...] = ("phase_1", "phase_2", "phase_3", "waiting_on_court")
REJECTIONS: tuple[Outcome, ...] = (
    "rejected_entry_type",
    "rejected_no_ieepa_line",
    "rejected_open_protest",
    "rejected_drawback",
    "rejected_reconciliation_filed",
)
PAYMENTS: tuple[Outcome, ...] = (
    "paid_in_full",
    "short",
    "missing_interest",
    "rejected_payment",
    "not_yet_paid",
)


class Product(StrictModel):
    id: str = Field(pattern=r"^P\d{3}$")
    family: str
    code: str = Field(pattern=r"^\d{4}\.\d{2}\.\d{2}\.\d{2}$")
    name: str
    description: str
    supplier: str
    origin: str
    unit_price: Decimal = Field(gt=0, decimal_places=2)
    yearly_units: int = Field(gt=0)
    facts: tuple[Fact, ...] = ()
    simulated: Literal[True] = True


class MeasureDuty(StrictModel):
    """One chapter 99 measure on an entry line, as the duty engine read it on the entry date."""

    line: str
    release: str
    rate: str
    status: Status
    amount: Decimal
    deposited: Decimal


class EntryLine(StrictModel):
    product: str
    code: str
    origin: str
    units: int = Field(gt=0)
    value: Decimal = Field(gt=0, decimal_places=2)
    base_line: str
    base_release: str
    base_rate: str
    base: Decimal
    measures: tuple[MeasureDuty, ...]

    def deposited(self) -> Decimal:
        return self.base + sum((m.deposited for m in self.measures), Decimal("0"))


class Entry(StrictModel):
    number: str = Field(pattern=r"^[A-Z0-9]{3}\d{8}$")
    type: str = Field(pattern=r"^\d{2}$")
    entry_date: date
    origin: str
    lines: tuple[EntryLine, ...] = Field(min_length=1)
    liquidation_date: date
    reconciliation: bool = False
    reconciliation_filed: bool = False
    protest: bool = False
    drawback: bool = False
    simulated: Literal[True] = True

    def liquidated(self, as_of: date) -> bool:
        return self.liquidation_date <= as_of

    def deposited(self) -> Decimal:
        return sum((line.deposited() for line in self.lines), Decimal("0"))


class Event(StrictModel):
    """Something that happened to an entry: it liquidated, a refund was paid, or a payment bounced."""

    kind: Literal["liquidation", "refund", "rejected_payment"]
    entry: str
    on: date
    principal: Decimal = Decimal("0")
    interest: Decimal = Decimal("0")
    simulated: Literal[True] = True


class Planted(StrictModel):
    """A case with known truth: one entry, the facts around it, and the outcome it was built to have."""

    id: str = Field(pattern=r"^[a-z_0-9]+-\d{2}$")
    outcome: Outcome
    as_of: date
    sued: bool
    entry: Entry
    events: tuple[Event, ...] = ()
    expected_principal: Decimal
    why: str
    simulated: Literal[True] = True
