"""A small synthetic schedule for the duty engine tests. Every row is made up for the tests: the codes
follow the real layout, Westmark and Eastmark are not places, and no rate here is a real rate."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from tenthdigit_schedule import store
from tenthdigit_schedule.fetch import Release

ADD = "The duty provided in the applicable subheading"


def row(
    htsno: str, indent: int, description: str, general: str = "", footnote: str = ""
) -> dict[str, object]:
    notes = [{"columns": ["general"], "marker": "", "type": "endnote", "value": footnote}] if footnote else []
    return {
        "htsno": htsno,
        "indent": str(indent),
        "description": description,
        "units": [],
        "general": general,
        "special": "",
        "other": "",
        "footnotes": notes,
    }


def chapter99(westmark: str) -> list[dict[str, object]]:
    return [
        row("9903", 0, "Temporary modifications"),
        row(
            "9903.88.15",
            1,
            "Except as provided in headings 9903.88.39, articles the product of China, as provided "
            "for in U.S. note 20(r) to this subchapter and as provided for in the subheadings "
            "enumerated in U.S. note 20(s)",
            f"{ADD} + 7.5%",
        ),
        row(
            "9903.88.39",
            1,
            "Articles the product of China, as provided for in U.S. note 20(t) to this subchapter",
            ADD,
        ),
        row(
            "9903.99.01",
            1,
            "Articles the product of any country, except for products described in headings "
            "9903.99.02\u20139903.99.03, as provided for in subdivision (v) of U.S. note 2 "
            "to this subchapter",
            f"{ADD} + 10%",
        ),
        row(
            "9903.99.02",
            1,
            "Except for products described in heading 9903.99.07, articles the product of "
            "Westmark or Northmark",
            f"{ADD} + {westmark}",
        ),
        row("9903.99.03", 1, "Articles the product of Eastmark that are entered after a date", f"{ADD} + 5%"),
        row(
            "9903.99.04",
            1,
            "Articles the product of any country, except for products described in heading 9903.99.02",
            f"{ADD} + 15%",
        ),
        row(
            "9903.99.05",
            1,
            "Articles the product of Westmark [Compiler's note: provision terminated.]",
            f"{ADD} + 50%",
        ),
        row(
            "9903.99.06",
            1,
            "Articles the product of any country determined to have been transshipped",
            f"{ADD} + 40%",
        ),
        row("9903.99.07", 1, "Articles the product of Westmark that are donations", ADD),
        row(
            "9903.99.08",
            1,
            "Articles the product of Southmark, as provided for in U.S. note 9(a) to this subchapter",
            f"{ADD} + 12%",
        ),
        row(
            "9903.99.09",
            1,
            "Except for products described in heading 9903.99.10, articles the product of Southmark",
            f"{ADD} + 8%",
        ),
        row(
            "9903.99.10",
            1,
            "Articles the product of Southmark, as provided for in U.S. note 9(b) to this subchapter",
            ADD,
        ),
    ]


def goods(plates: str, footnote: str) -> list[dict[str, object]]:
    return [
        row("6911", 0, "Tableware of porcelain or china:"),
        row("6911.10", 1, "Tableware and kitchenware:"),
        row("6911.10.10", 2, "Hotel or restaurant ware", plates, footnote),
        row("6911.10.10.00", 3, "Plates"),
        row("7013", 0, "Glassware of a kind used for table or kitchen purposes:"),
        row("7013.37", 1, "Other drinking glasses"),
        row("7013.37.10", 2, "Cut or engraved", "3¢ each + 7.6%"),
        row("7013.37.10.00", 3, "Tumblers"),
        row("7323", 0, "Table, kitchen or other household articles of iron or steel:"),
        row("7323.93.00", 1, "Of stainless steel", "Free"),
        row("7323.93.00.80", 2, "Other"),
        row("9405", 0, "Luminaires:"),
        row("9405.11", 1, "Chandeliers", "a rate of 3.9% on the drained weight"),
        row("9405.11.00.00", 2, "Of brass"),
    ]


BASIC = [*goods("25%", "See 9903.88.15. "), *chapter99("20%")]
REV1 = [*goods("20%", "See 9903.88.15. "), *chapter99("30%")]
CHANGE = date(2025, 6, 1)


def built(folder: Path) -> store.Store:
    releases = [
        (Release("2025HTSBasic", "Basic", date(2025, 1, 1), None), BASIC, "a" * 64),
        (Release("2025HTSRev1", "Revision 1", CHANGE, None), REV1, "b" * 64),
    ]
    versions, rels, quarantine = store.build(releases)
    store.write(folder, versions, rels, quarantine)
    return store.Store(folder)
