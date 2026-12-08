"""Turn each dataset's rows into precedents.

HSCodeComp rows carry a product title, a JSON object of attributes, a category path and a US code.
The description kept here is the title, the attributes that describe the goods, and the category
path. Attributes that name a brand, a seller, a model number or a place of sale are dropped, and so
is the prompt the dataset ships, which names the answer format and websites to consult.

The ATLAS adapter is written once its files have been read, so that it matches their real fields.
"""

from __future__ import annotations

import json
from collections.abc import Iterable

from tenthdigit_bench.records import Precedent

DROPPED_ATTRIBUTES = frozenset(
    {
        "brand name",
        "brand",
        "model number",
        "model",
        "cn",
        "origin",
        "place of origin",
        "sold in",
        "measurement unit",
        "each pack",
        "package weight",
        "package size - length (cm)",
        "package size - width (cm)",
        "package size - height (cm)",
        "hign-concerned chemical",
        "high-concerned chemical",
    }
)


def hscodecomp(rows: Iterable[dict[str, object]]) -> list[Precedent]:
    out: list[Precedent] = []
    for position, row in enumerate(rows):
        attributes: dict[str, object] = {}
        raw = row.get("product_attributes")
        if isinstance(raw, str) and raw.strip():
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = {}
            if isinstance(parsed, dict):
                attributes = parsed
        kept = [
            f"{k}: {v}"
            for k, v in attributes.items()
            if k.strip().lower() not in DROPPED_ATTRIBUTES and str(v).strip() and "null" not in str(v).lower()
        ]
        categories = []
        for level in range(1, 6):
            value = str(row.get(f"cate_lv{level}_desc") or "").strip()
            if value and value not in categories:
                categories.append(value)
        parts = [str(row.get("product_name") or "").strip(), "; ".join(kept), " > ".join(categories)]
        description = ". ".join(p for p in parts if p)
        code = str(row.get("hs_code") or "").strip().zfill(10)
        out.append(
            Precedent(
                row_id=f"hscodecomp:transfer:{position}",
                source="hscodecomp",
                split="transfer",
                description=description,
                code=code,
            )
        )
    return out
