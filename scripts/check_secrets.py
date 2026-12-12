"""The secret scan. No key, token or private key is committed anywhere in the repository.

Every file git tracks or would track is read, data and fixtures included, because a key in a cassette
or a fixture leaks as surely as one in code. Each pattern is the published shape of a real credential,
so a key name or a placeholder does not trip it. Patterns are built from parts so this file does not
match itself.

python scripts/check_secrets.py
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

PATTERNS: dict[str, re.Pattern[str]] = {
    "an AWS access key": re.compile("AK" + r"IA[0-9A-Z]{16}"),
    "a GitHub token": re.compile("gh" + r"[pousr]_[A-Za-z0-9]{36,}"),
    "a GitHub fine grained token": re.compile("github" + r"_pat_[A-Za-z0-9_]{60,}"),
    "a Google API key": re.compile("AI" + r"za[0-9A-Za-z_\-]{35}"),
    "a Groq key": re.compile("gs" + r"k_[A-Za-z0-9]{40,}"),
    "a Hugging Face token": re.compile(r"(?<![A-Za-z0-9_])" + "h" + r"f_[A-Za-z0-9]{34,}"),
    "an OpenAI or Anthropic key": re.compile(
        r"(?<![A-Za-z0-9_\-])" + "s" + r"k-(?:ant-|proj-)?(?=[A-Za-z0-9_\-]*[0-9])[A-Za-z0-9_\-]{32,}"
    ),
    "a Stripe secret key": re.compile("s" + r"k_(?:live|test)_[A-Za-z0-9]{24,}"),
    "a Slack token": re.compile("xo" + r"x[baprs]-[A-Za-z0-9\-]{10,}"),
    "a private key": re.compile(
        "-----BEGIN " + r"(?:RSA |EC |OPENSSH |DSA |ENCRYPTED |PGP )?PRIVATE KEY(?: BLOCK)?-----"
    ),
    "a database address with a password": re.compile(
        "postgres" + r"(?:ql)?(?:\+[a-z0-9]+)?://[A-Za-z0-9_.\-]+:[^@\s/'\"]{6,}@"
    ),
}


def tracked(root: Path) -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=root,
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8")
    return [root / p for p in out.split("\0") if p]


def find(text: str) -> list[str]:
    return [name for name, pattern in PATTERNS.items() if pattern.search(text)]


def check(root: Path, files: list[Path] | None = None) -> int:
    targets = files if files is not None else [p for p in tracked(root) if p.is_file()]
    if not targets:
        raise ValueError("the secret scan found no files to read")
    problems: list[str] = []
    for path in targets:
        text = path.read_bytes().decode("utf-8", errors="replace")
        found = find(text)
        if found:
            problems.append(f"{path.relative_to(root)}: {', '.join(found)}")
    if problems:
        raise ValueError("secret scan failed, remove the credential and rotate it:\n" + "\n".join(problems))
    return len(targets)


if __name__ == "__main__":
    print(f"secret scan: passed on {check(Path(__file__).resolve().parents[1])} files")
