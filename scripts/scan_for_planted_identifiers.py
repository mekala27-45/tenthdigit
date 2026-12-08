"""Scan everything published, logged or traced for an identity that should not be there.

Ported from Readback. What counts here: a Luhn valid card number, a Social Security number pattern,
an email address outside the allowed list, a phone number in the answer log or the traces, an
importer of record number pattern (a tax identifier written NN-NNNNNNN), and any token on the planted
list in data/planted_identifiers.txt. The planted list holds what the tests plant (a party name, an
email, a phone number inside a product description) and then expect redaction to remove.

The author's own commit address appears once, in docs/SPEC.md, because the build prompt names it as
the commit identity. It is the only personal address allowed, and only there.
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Iterable
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

SSN = re.compile(r"(?<!\d)(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?!\d)")
EIN = re.compile(r"(?<![\w-])\d{2}-\d{7}(?![\w-])")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PAN = re.compile(r"(?<![\w.-])(?:\d[ -]?){13,19}(?![\w-])")
PHONE = re.compile(r"(?<![\w.])(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?![\w])")
SCAN_GLOBS = (
    "results/**/*.json",
    "results/**/*.csv",
    "results/**/*.parquet",
    "results/**/*.md",
    "evidence/**/*",
    "data/**/*.json",
    "data/**/*.md",
    "data/**/*.csv",
    "fixtures/**/*.json",
    "fixtures/**/*.csv",
    "evals/cassettes/**/*.json",
    "docs/**/*.md",
    "engagement/**/*.md",
    "README.md",
    "RESULTS.md",
    "web/public/data/**/*",
    "web/out/**/*.html",
    "logs/**/*.log",
)
PHONE_ROOTS = ("results/answers", "results/traces", "evals/cassettes", "logs")
PLANTED_FILE = Path("data/planted_identifiers.txt")
ALLOWED_EMAIL_DOMAINS = ("example.com", "example.org", "example.net", "tenthdigit.example", "anthropic.com")
AUTHOR_ADDRESS_FILES = {"docs/SPEC.md": "mekalaajayk" + "@" + "gmail.com"}


def luhn_valid(digits: str) -> bool:
    total = 0
    for position, char in enumerate(reversed(digits)):
        number = int(char)
        if position % 2 == 1:
            number *= 2
            if number > 9:
                number -= 9
        total += number
    return total % 10 == 0


def find_card_numbers(text: str) -> list[str]:
    found: list[str] = []
    for match in PAN.finditer(text):
        digits = re.sub(r"[ -]", "", match.group(0))
        if 13 <= len(digits) <= 19 and len(set(digits)) > 1 and luhn_valid(digits):
            found.append(digits)
    return found


def load_planted(root: Path) -> set[str]:
    path = root / PLANTED_FILE
    if not path.exists():
        return set()
    return {
        line.strip().lower()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    }


def _without_ns(value: object) -> object:
    """The same JSON with every nanosecond timestamp (a key ending in _ns) left out."""
    if isinstance(value, dict):
        return {k: _without_ns(v) for k, v in value.items() if not str(k).endswith("_ns")}
    if isinstance(value, list):
        return [_without_ns(v) for v in value]
    return value


def text_of(path: Path) -> str:
    if path.suffix == ".parquet":
        import pyarrow.parquet as pq

        table = pq.read_table(path)
        parts: list[str] = [",".join(table.column_names)]
        for name in table.column_names:
            column = table.column(name)
            if str(column.type) in {"string", "large_string"}:
                parts.extend(str(v) for v in set(column.to_pylist()) if v is not None)
        return "\n".join(parts)
    if path.suffix == ".json":
        try:
            return json.dumps(_without_ns(json.loads(path.read_text(encoding="utf-8"))), ensure_ascii=False)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return ""
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return ""


def findings(
    text: str, planted: set[str], *, phones: bool = False, author_address: str | None = None
) -> list[str]:
    out = [f"card number ending {pan[-4:]}" for pan in find_card_numbers(text)]
    if phones:
        out += [f"phone number ending {m.group(0)[-4:]}" for m in PHONE.finditer(text)]
    out += [f"SSN pattern {m.group(0)[:3]}-XX-XXXX" for m in SSN.finditer(text)]
    out += [f"tax identifier pattern {m.group(0)[:2]}-XXXXXXX" for m in EIN.finditer(text)]
    for match in EMAIL.finditer(text):
        address = match.group(0)
        if address.lower() == (author_address or "").lower():
            continue
        if not address.lower().endswith(ALLOWED_EMAIL_DOMAINS):
            out.append(f"email address at {address.split('@')[1]}")
    if planted:
        lowered = text.lower()
        out.extend(f"planted identifier {token!r}" for token in sorted(planted) if token in lowered)
    return out


def targets(root: Path) -> list[Path]:
    found: list[Path] = []
    for pattern in SCAN_GLOBS:
        found.extend(p for p in root.glob(pattern) if p.is_file() and "node_modules" not in p.parts)
    return sorted(set(found))


def check(root: Path, files: Iterable[Path] | None = None, planted: set[str] | None = None) -> int:
    scan = list(files) if files is not None else targets(root)
    if not scan:
        raise ValueError("the identifier scan found no files to scan")
    tokens = planted if planted is not None else load_planted(root)
    problems: list[str] = []
    for path in scan:
        if path.name == PLANTED_FILE.name:
            continue
        rel = path.relative_to(root).as_posix()
        phones = rel.startswith(PHONE_ROOTS)
        author = AUTHOR_ADDRESS_FILES.get(rel)
        for finding in findings(text_of(path), tokens, phones=phones, author_address=author):
            problems.append(f"{rel}: {finding}")
    if problems:
        raise ValueError("identifier scan failed:\n" + "\n".join(problems[:50]))
    return len(scan)


if __name__ == "__main__":
    count = check(Path(__file__).resolve().parents[1])
    print(
        f"identifier scan: {count} files, no card numbers, SSN or tax identifier patterns, addresses, "
        "phone numbers in the logs or planted tokens"
    )
