from pathlib import Path

from fastapi.testclient import TestClient

from app.ingestion.csv_importer import import_csv
from app.main import app
from app.ml.anomalies import detect_anomalies


def _seed_db(db_path: Path, rows: list[tuple[str, str, int, str]]) -> None:
    """Insert transactions via CSV import to keep a single code path."""
    csv_path = db_path.with_suffix(".csv")
    lines = ["date,description,amount,currency"]
    for d, desc, cents, curr in rows:
        lines.append(f"{d},{desc},{cents / 100:.2f},{curr}")
    csv_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    import_csv(csv_path, db_path)


def test_detects_large_charge_and_duplicate(tmp_path: Path):
    db = tmp_path / "anom.db"
    _seed_db(
        db,
        [
            ("2026-01-05", "STARBUCKS", -500, "USD"),
            ("2026-01-06", "STARBUCKS", -500, "USD"),
            ("2026-01-07", "STARBUCKS", -500, "USD"),
            ("2026-01-08", "STARBUCKS CATERING", -50000, "USD"),
            ("2026-02-01", "AMAZON", -12999, "USD"),
            ("2026-02-02", "AMAZON", -12999, "USD"),
            ("2026-02-10", "ACME PAYROLL", 320000, "USD"),
        ],
    )

    items = detect_anomalies(db)
    types = {a["type"] for a in items}
    assert "large_charge" in types
    assert "possible_duplicate" in types

    large = [a for a in items if a["type"] == "large_charge"]
    assert any(a["description"] == "STARBUCKS CATERING" for a in large)

    dup = [a for a in items if a["type"] == "possible_duplicate"]
    assert any(a["description"] == "AMAZON" for a in dup)


def test_no_anomalies_on_normal_data(tmp_path: Path):
    db = tmp_path / "normal.db"
    _seed_db(
        db,
        [
            ("2026-01-05", "STARBUCKS", -500, "USD"),
            ("2026-01-07", "TRADER JOES", -8000, "USD"),
            ("2026-01-10", "SHELL GAS", -4500, "USD"),
            ("2026-02-01", "ACME PAYROLL", 320000, "USD"),
        ],
    )
    assert detect_anomalies(db) == []


def test_anomalies_endpoint(tmp_path: Path, monkeypatch):
    db = tmp_path / "api_anom.db"
    monkeypatch.setenv("SPENDWISE_DB_PATH", str(db))
    _seed_db(
        db,
        [
            ("2026-01-05", "STARBUCKS", -500, "USD"),
            ("2026-01-06", "STARBUCKS", -500, "USD"),
            ("2026-01-07", "STARBUCKS", -500, "USD"),
            ("2026-01-08", "STARBUCKS CATERING", -50000, "USD"),
        ],
    )

    client = TestClient(app)
    resp = client.get("/api/anomalies")
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] >= 1
    assert any(a["type"] == "large_charge" for a in data["anomalies"])
