"""The three tests every gate has: a clean pass, a deliberate violation, and a refusal over nothing."""

from __future__ import annotations

from pathlib import Path

import pytest
from tenthdigit_core.statements import STATEMENT

from scripts import (
    check_no_em_dash,
    check_secrets,
    check_statement,
    check_vocabulary,
    scan_for_planted_identifiers,
)


def test_dash_gate_passes_clean_text(tmp_path: Path) -> None:
    f = tmp_path / "a.md"
    f.write_text("Ranges use to, asides use commas.\n", encoding="utf-8")
    assert check_no_em_dash.check(tmp_path, [f]) == 1


def test_dash_gate_catches_an_em_dash(tmp_path: Path) -> None:
    f = tmp_path / "a.md"
    f.write_text("one " + chr(0x2014) + " two\n", encoding="utf-8")
    with pytest.raises(ValueError, match="em dash"):
        check_no_em_dash.check(tmp_path, [f])


def test_dash_gate_refuses_nothing(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no files"):
        check_no_em_dash.check(tmp_path, [])


def test_vocabulary_gate_passes_plain_text(tmp_path: Path) -> None:
    f = tmp_path / "a.md"
    f.write_text("The gate reads every number back.\n", encoding="utf-8")
    assert check_vocabulary.check(tmp_path, [f]) == 1


def test_vocabulary_gate_catches_a_banned_phrase(tmp_path: Path) -> None:
    f = tmp_path / "a.md"
    f.write_text("We " + "lever" + "age the warehouse.\n", encoding="utf-8")
    with pytest.raises(ValueError, match="vocabulary"):
        check_vocabulary.check(tmp_path, [f])


def test_vocabulary_gate_refuses_nothing(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no files"):
        check_vocabulary.check(tmp_path, [])


def test_statement_gate_passes_a_surface_with_it(tmp_path: Path) -> None:
    f = tmp_path / "README.md"
    f.write_text("# x\n\n> " + STATEMENT + "\n", encoding="utf-8")
    assert check_statement.check(tmp_path, [f]) == 1


def test_statement_gate_catches_a_missing_statement(tmp_path: Path) -> None:
    f = tmp_path / "README.md"
    f.write_text("# x\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing the statement"):
        check_statement.check(tmp_path, [f])


def test_statement_gate_refuses_nothing(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no surfaces"):
        check_statement.check(tmp_path, [])


def test_vocabulary_gate_catches_a_loaded_policy_word(tmp_path: Path) -> None:
    f = tmp_path / "a.md"
    f.write_text("The new rate is " + "un" + "fair to importers.\n", encoding="utf-8")
    with pytest.raises(ValueError, match="vocabulary"):
        check_vocabulary.check(tmp_path, [f])


def test_vocabulary_gate_does_not_read_the_spec(tmp_path: Path) -> None:
    spec = tmp_path / "docs" / "SPEC.md"
    spec.parent.mkdir()
    spec.write_text("The list bans " + "vic" + "tory.\n", encoding="utf-8")
    other = tmp_path / "a.md"
    other.write_text("plain\n", encoding="utf-8")
    assert check_vocabulary.check(tmp_path, [spec, other]) == 1


def test_identifier_scan_passes_clean_text(tmp_path: Path) -> None:
    f = tmp_path / "a.md"
    f.write_text("Heading 9403 had 412 lines in release 2026HTSBasic, code 9403.60.8081.\n", encoding="utf-8")
    assert scan_for_planted_identifiers.check(tmp_path, [f], planted=set()) == 1


def test_identifier_scan_catches_an_email_a_card_and_a_planted_token(tmp_path: Path) -> None:
    f = tmp_path / "a.md"
    f.write_text("mail jane.doe@gmail.com card 4111 1111 1111 1111 acct ZZ-PLANTED-77\n", encoding="utf-8")
    with pytest.raises(ValueError) as err:
        scan_for_planted_identifiers.check(tmp_path, [f], planted={"zz-planted-77"})
    text = str(err.value)
    assert "email" in text and "card number" in text and "planted identifier" in text


def test_identifier_scan_catches_a_phone_number_in_the_answer_log(tmp_path: Path) -> None:
    log = tmp_path / "results" / "answers"
    log.mkdir(parents=True)
    f = log / "a.json"
    f.write_text('{"question": "call me at 201-555-0143"}', encoding="utf-8")
    with pytest.raises(ValueError, match="phone number"):
        scan_for_planted_identifiers.check(tmp_path, [f], planted=set())


def test_identifier_scan_skips_nanosecond_timestamps_but_not_the_same_digits_elsewhere(
    tmp_path: Path,
) -> None:
    luhn = "4111111111111111"
    clean = tmp_path / "spans.json"
    clean.write_text(f'{{"spans": [{{"start_ns": {luhn}, "name": "chat"}}]}}', encoding="utf-8")
    assert scan_for_planted_identifiers.check(tmp_path, [clean], planted=set()) == 1
    dirty = tmp_path / "rows.json"
    dirty.write_text(f'{{"rows": [{{"account": {luhn}}}]}}', encoding="utf-8")
    with pytest.raises(ValueError, match="card number"):
        scan_for_planted_identifiers.check(tmp_path, [dirty], planted=set())


def test_identifier_scan_catches_a_tax_identifier_pattern(tmp_path: Path) -> None:
    f = tmp_path / "a.md"
    f.write_text("importer number 12-3456789\n", encoding="utf-8")
    with pytest.raises(ValueError, match="tax identifier"):
        scan_for_planted_identifiers.check(tmp_path, [f], planted=set())


def test_identifier_scan_allows_the_author_address_only_in_the_spec(tmp_path: Path) -> None:
    address = "mekalaajayk" + "@" + "gmail.com"
    spec = tmp_path / "docs" / "SPEC.md"
    spec.parent.mkdir()
    spec.write_text(f"Commits are authored as {address}.\n", encoding="utf-8")
    assert scan_for_planted_identifiers.check(tmp_path, [spec], planted=set()) == 1
    readme = tmp_path / "README.md"
    readme.write_text(f"Write to {address}.\n", encoding="utf-8")
    with pytest.raises(ValueError, match="email"):
        scan_for_planted_identifiers.check(tmp_path, [readme], planted=set())


def test_identifier_scan_refuses_nothing(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no files"):
        scan_for_planted_identifiers.check(tmp_path, [], planted=set())


def test_secret_scan_passes_a_key_name(tmp_path: Path) -> None:
    f = tmp_path / "a.yml"
    f.write_text("env:\n  GROQ_API_KEY: ${{ secrets.GROQ_API_KEY }}\n", encoding="utf-8")
    assert check_secrets.check(tmp_path, [f]) == 1


def test_secret_scan_catches_a_token(tmp_path: Path) -> None:
    f = tmp_path / "a.py"
    f.write_text('TOKEN = "' + "gh" + "p_" + "A1b2C3d4" * 5 + '"\n', encoding="utf-8")
    with pytest.raises(ValueError, match="GitHub token"):
        check_secrets.check(tmp_path, [f])


def test_secret_scan_catches_a_password_in_a_database_address(tmp_path: Path) -> None:
    f = tmp_path / "a.env"
    f.write_text("DATABASE_URL=" + "postgres" + "ql://owner:s3cretpass@host/db\n", encoding="utf-8")
    with pytest.raises(ValueError, match="database address"):
        check_secrets.check(tmp_path, [f])


def test_secret_scan_refuses_nothing(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no files"):
        check_secrets.check(tmp_path, [])


@pytest.mark.parametrize(
    ("text", "name"),
    [
        ("h" + "f_" + "aBcDeFgH1jKlMnOpQrStUvWxYz0123456789", "Hugging Face"),
        ("s" + "k_live_" + "A1b2C3d4" * 4, "Stripe"),
        ("-----BEGIN " + "PGP PRIVATE KEY BLOCK-----", "private key"),
        ("-----BEGIN " + "ENCRYPTED PRIVATE KEY-----", "private key"),
        ("postgres" + "ql+asyncpg://owner:s3cretpass@host/db", "database address"),
    ],
)
def test_secret_scan_catches_more_shapes(tmp_path: Path, text: str, name: str) -> None:
    f = tmp_path / "a.txt"
    f.write_text(text + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match=name):
        check_secrets.check(tmp_path, [f])


def test_secret_scan_passes_long_kebab_case_words(tmp_path: Path) -> None:
    f = tmp_path / "a.md"
    f.write_text("the-desk-abstains-when-the-schedule-text-is-unclear\n", encoding="utf-8")
    assert check_secrets.check(tmp_path, [f]) == 1


def test_secret_scan_reads_a_file_that_is_not_utf8(tmp_path: Path) -> None:
    f = tmp_path / "a.json"
    f.write_bytes(b"caf\xe9 " + ("gh" + "p_" + "A1b2C3d4" * 5).encode())
    with pytest.raises(ValueError, match="GitHub token"):
        check_secrets.check(tmp_path, [f])
