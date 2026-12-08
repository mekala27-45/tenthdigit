"""The normalized record every track is built from.

A precedent is a product description with the code a ruling gave it. The dataset adapters turn each
source's rows into these; nothing downstream reads a source's own field names. The row id is stable:
the source, the split and the row's position in its file, so a result can cite a precedent by id.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Literal

from pydantic import Field, field_validator
from tenthdigit_core.model import StrictModel

Split = Literal["train", "validation", "test", "dev", "catalog", "transfer", "fresh"]

LEVELS = (2, 4, 6, 8, 10)


class Precedent(StrictModel):
    row_id: str
    source: str
    split: Split
    description: str = Field(min_length=1)
    code: str
    reasoning: str = ""

    @field_validator("code")
    @classmethod
    def _ten_digits(cls, value: str) -> str:
        digits = re.sub(r"\D", "", value)
        if len(digits) not in (6, 8, 10):
            raise ValueError(f"a precedent code needs 6, 8 or 10 digits, got {value!r}")
        return digits

    def at(self, level: int) -> str:
        return self.code[:level]


def normalize_text(text: str) -> str:
    """Lower case, accents folded, punctuation dropped, whitespace collapsed. Used for duplicate checks."""
    folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", folded).split())
