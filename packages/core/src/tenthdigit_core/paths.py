"""Where things live. Every path is relative to the repository root, found once."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def root() -> Path:
    env = os.environ.get("TENTHDIGIT_ROOT")
    if env:
        return Path(env).resolve()
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "AGENTS.md").exists() and (parent / "pyproject.toml").exists():
            return parent
    return Path.cwd().resolve()


def providers_dir() -> Path:
    return root() / "providers"


def evals_dir() -> Path:
    return root() / "evals"


def skills_dir() -> Path:
    return root() / "skills"
