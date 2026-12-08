"""The three tracks, never mixed.

Track A is the published split. The 200 test rows are scored once per frozen system; everything is
chosen on validation. Two slices are carved out of train with a fixed seed before any training:

- a development slice of 2,000 rows for calibration, conformal sets and thresholds, because 200
  validation rows are too few for that;
- a catalog slice of 300 rows, held out of all training, from which the simulated importer's catalog
  is drawn in Phase 4.

Train is smaller by both slices, and every Track A result says so. Track B is HSCodeComp, scored at
four and six digits and never trained on. Track C is the fresh set Ajay collects by hand, reported
only when its file exists.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass

from tenthdigit_bench.records import Precedent

SEED = 20261208
DEV_SIZE = 2_000
CATALOG_SIZE = 300


@dataclass(frozen=True)
class TrackA:
    train: tuple[Precedent, ...]
    dev: tuple[Precedent, ...]
    catalog: tuple[Precedent, ...]
    validation: tuple[Precedent, ...]
    test: tuple[Precedent, ...]
    published_train_rows: int

    def counts(self) -> dict[str, int]:
        return {
            "published_train": self.published_train_rows,
            "train": len(self.train),
            "dev": len(self.dev),
            "catalog": len(self.catalog),
            "validation": len(self.validation),
            "test": len(self.test),
        }


def carve(
    train: Sequence[Precedent],
    validation: Sequence[Precedent],
    test: Sequence[Precedent],
    *,
    catalog_eligible: frozenset[str] | None = None,
    dev_size: int = DEV_SIZE,
    catalog_size: int = CATALOG_SIZE,
    seed: int = SEED,
) -> TrackA:
    """Split the published train into train, dev and catalog with a fixed seed.

    catalog_eligible, when given, limits the catalog slice to rows whose code is in the set (the
    importer's goods families, with labels valid in the schedule in force). The catalog is drawn
    first so that the dev slice never takes rows the catalog needs.
    """
    if dev_size + catalog_size >= len(train):
        raise ValueError("the slices would take all of train")
    rng = random.Random(seed)
    order = list(range(len(train)))
    rng.shuffle(order)
    eligible = [i for i in order if catalog_eligible is None or train[i].code in catalog_eligible]
    if len(eligible) < catalog_size:
        raise ValueError(f"only {len(eligible)} rows are eligible for a catalog of {catalog_size}")
    catalog_ids = set(eligible[:catalog_size])
    rest = [i for i in order if i not in catalog_ids]
    dev_ids = set(rest[:dev_size])
    keep = [i for i in range(len(train)) if i not in catalog_ids and i not in dev_ids]

    def relabel(i: int, split: str) -> Precedent:
        return train[i].model_copy(update={"split": split})

    return TrackA(
        train=tuple(train[i] for i in keep),
        dev=tuple(relabel(i, "dev") for i in sorted(dev_ids)),
        catalog=tuple(relabel(i, "catalog") for i in sorted(catalog_ids)),
        validation=tuple(validation),
        test=tuple(test),
        published_train_rows=len(train),
    )
