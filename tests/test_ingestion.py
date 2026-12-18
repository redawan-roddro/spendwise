from pathlib import Path

import pytest

from app.db import get_connection
from app.ingestion.csv_importer import (
    compute_dedupe_hash,
    import_csv,
    normalize_description,
    parse_amount_to_cents,
    parse_date,
)


def test_parse_date_iso_and_us():
    assert parse_date("2026-01-05") == "2026-01-05"
    assert parse_date("01/09/2026") == "2026-01-09"


def test_parse_date_invalid():
    with pytest.raises(ValueError):
        parse_date("not-a-date")


def test_parse_amount_to_cents():
    assert parse_amount_to_cents("-4.75") == -475
    assert parse_amount_to_cents("3,200.00") == 320000
    assert parse_amount_to_cents("(12.50)") == -1250


def test_parse_amount_invalid():
    with pytest.raises(ValueError):
        parse_amount_to_cents("abc")


def test_normalize_description():
    assert normalize_description("  STARBUCKS   Store #123 ") == "starbucks store #123"


def test_compute_dedupe_hash_stable():
    h1 = compute_dedupe_hash("2026-01-05", "STARBUCKS Store", -475, "usd")
    h2 = compute_dedupe_hash("2026-01-05", "  starbucks   store ", -475, "USD")
    assert h1 == h2


def test_import_csv_deduplicates(tmp_path: Path):
    csv_file = tmp_path / "bank.csv"
    csv_file.write_text(
        "date,description,amount,currency\n"
        "2026-01-05,STARBUCKS,-4.75,USD\n"
        "2026-01-05,STARBUCKS,-4.75,USD\n"
        "01/09/2026,NETFLIX,-15.99,USD\n"
        "bad-date,BROKEN,-1.00,USD\n",
        encoding="utf-8",
    )
    db_file = tmp_path / "test.db"

    first = import_csv(csv_file, db_file)
    assert first == {"total": 4, "imported": 2, "duplicates": 1, "invalid": 1}

    second = import_csv(csv_file, db_file)
    assert second == {"total": 4, "imported": 0, "duplicates": 3, "invalid": 1}

    conn = get_connection(db_file)
    count = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
    conn.close()
    assert count == 2

