import io
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


def test_import_and_list_transactions(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "api_test.db"
    monkeypatch.setenv("SPENDWISE_DB_PATH", str(db_file))

    client = TestClient(app)

    csv_bytes = (
        b"date,description,amount,currency\n"
        b"2026-01-05,STARBUCKS,-4.75,USD\n"
        b"2026-01-05,STARBUCKS,-4.75,USD\n"
        b"2026-01-09,NETFLIX,-15.99,USD\n"
    )

    response = client.post(
        "/api/transactions/import",
        files={"file": ("bank.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    assert response.status_code == 200
    assert response.json()["imported"] == 2
    assert response.json()["duplicates"] == 1

    list_response = client.get("/api/transactions")
    assert list_response.status_code == 200
    data = list_response.json()
    assert len(data) == 2
    assert data[0]["description"] == "NETFLIX"
    assert data[0]["amount_cents"] == -1599
    assert data[1]["description"] == "STARBUCKS"


def test_import_rejects_non_csv(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "api_test.db"
    monkeypatch.setenv("SPENDWISE_DB_PATH", str(db_file))

    client = TestClient(app)
    response = client.post(
        "/api/transactions/import",
        files={"file": ("notes.txt", io.BytesIO(b"hello"), "text/plain")},
    )
    assert response.status_code == 200
    assert response.json()["error"] == "Please upload a .csv file"
