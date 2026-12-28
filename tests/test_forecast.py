from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.ml.forecaster import forecast_spending


def test_forecast_empty_history():
    result = forecast_spending([])
    assert result["forecast"] == []
    assert result["evaluation"]["chosen_model"] == "none"


def test_forecast_selects_linear_regression_on_trend():
    monthly = [
        {"month": f"2026-{i:02d}", "spend_cents": 10000 + (i - 1) * 5000}
        for i in range(1, 7)
    ]
    result = forecast_spending(monthly, horizon=3)

    assert result["evaluation"]["chosen_model"] == "linear_regression"
    assert result["evaluation"]["model_mae_cents"] < result["evaluation"]["baseline_mae_cents"]
    assert [f["month"] for f in result["forecast"]] == ["2026-07", "2026-08", "2026-09"]
    assert [f["spend_cents"] for f in result["forecast"]] == [40000, 45000, 50000]


def test_forecast_selects_naive_on_flat_history():
    monthly = [
        {"month": f"2026-{i:02d}", "spend_cents": 12000}
        for i in range(1, 5)
    ]
    result = forecast_spending(monthly, horizon=2)

    assert result["evaluation"]["chosen_model"] == "naive_last_value"
    assert [f["spend_cents"] for f in result["forecast"]] == [12000, 12000]


def test_forecast_endpoint_empty_db(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "forecast_api.db"
    monkeypatch.setenv("SPENDWISE_DB_PATH", str(db_file))

    client = TestClient(app)
    response = client.get("/api/forecast")
    assert response.status_code == 200
    data = response.json()
    assert data["forecast"] == []
    assert data["evaluation"]["chosen_model"] == "none"

