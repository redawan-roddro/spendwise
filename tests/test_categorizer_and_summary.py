import io
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.ml.categorizer import categorize_description


def test_categorize_description_rules():
    assert categorize_description("STARBUCKS STORE #123", -475) == "dining"
    assert categorize_description("TRADER JOES GROCERY", -8240) == "groceries"
    assert categorize_description("NETFLIX SUBSCRIPTION", -1599) == "subscriptions"
    assert categorize_description("ACME PAYROLL DEPOSIT", 320000) == "income"
    assert categorize_description("SOMETHING UNKNOWN", -100) == "uncategorized"
    assert categorize_description("UNKNOWN REFUND", 500) == "income"


def test_summary_endpoint(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "summary_test.db"
    monkeypatch.setenv("SPENDWISE_DB_PATH", str(db_file))

    client = TestClient(app)

    csv_bytes = (
        b"date,description,amount,currency\n"
        b"2026-01-05,STARBUCKS,-4.75,USD\n"
        b"2026-01-06,ACME PAYROLL DEPOSIT,\"3,200.00\",USD\n"
        b"2026-01-07,TRADER JOES GROCERY,-82.40,USD\n"
        b"2026-02-02,NETFLIX SUBSCRIPTION,-15.99,USD\n"
    )

    upload = client.post(
        "/api/transactions/import",
        files={"file": ("bank.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    assert upload.status_code == 200
    assert upload.json()["imported"] == 4

    summary = client.get("/api/summary")
    assert summary.status_code == 200
    data = summary.json()

    assert data["transaction_count"] == 4
    assert data["total_spend_cents"] == 10314
    assert data["total_income_cents"] == 320000
    assert data["net_cents"] == 309686
    assert len(data["monthly"]) == 2
    assert data["monthly"][0]["month"] == "2026-01"
    assert data["monthly"][1]["month"] == "2026-02"

    categories = {c["category"]: c["spend_cents"] for c in data["by_category"]}
    assert categories["dining"] == 475
    assert categories["groceries"] == 8240
    assert categories["subscriptions"] == 1599
