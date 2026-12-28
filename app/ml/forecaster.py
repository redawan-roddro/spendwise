from typing import Any

import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

from app.db import get_connection, init_db


def _next_month(label: str) -> str:
    year, mon = map(int, label.split("-"))
    mon += 1
    if mon > 12:
        mon = 1
        year += 1
    return f"{year:04d}-{mon:02d}"


def get_monthly_spend(db_path: Any = None) -> list[dict[str, Any]]:
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT
                substr(date, 1, 7) AS month,
                COALESCE(SUM(CASE WHEN amount_cents < 0 THEN -amount_cents ELSE 0 END), 0) AS spend_cents
            FROM transactions
            GROUP BY month
            ORDER BY month ASC
            """
        ).fetchall()
        return [{"month": r["month"], "spend_cents": int(r["spend_cents"])} for r in rows]
    finally:
        conn.close()


def forecast_spending(monthly: list[dict[str, Any]], horizon: int = 3) -> dict[str, Any]:
    if not monthly:
        return {
            "historical": [],
            "forecast": [],
            "evaluation": {
                "holdout_month": None,
                "actual_cents": None,
                "baseline_predicted_cents": None,
                "model_predicted_cents": None,
                "baseline_mae_cents": None,
                "model_mae_cents": None,
                "chosen_model": "none",
            },
        }

    spends = [int(m["spend_cents"]) for m in monthly]
    n = len(spends)

    baseline_mae: float | None = None
    model_mae: float | None = None
    baseline_pred: float | None = None
    model_pred: float | None = None

    if n >= 3:
        train_x = np.arange(n - 1).reshape(-1, 1)
        train_y = np.array(spends[:-1], dtype=float)
        test_x = np.array([[n - 1]], dtype=float)
        test_y = np.array([spends[-1]], dtype=float)

        baseline_pred_val = float(spends[-2])
        baseline_mae = float(mean_absolute_error(test_y, [baseline_pred_val]))
        baseline_pred = baseline_pred_val

        holdout_model = LinearRegression()
        holdout_model.fit(train_x, train_y)
        model_pred_val = float(holdout_model.predict(test_x)[0])
        model_mae = float(mean_absolute_error(test_y, [model_pred_val]))
        model_pred = model_pred_val

    if n >= 3 and model_mae is not None and baseline_mae is not None and model_mae < baseline_mae:
        chosen = "linear_regression"
    else:
        chosen = "naive_last_value"

    future_indices = np.arange(n, n + horizon).reshape(-1, 1)
    naive_future = [spends[-1]] * horizon

    if chosen == "linear_regression":
        full_model = LinearRegression()
        full_model.fit(np.arange(n).reshape(-1, 1), np.array(spends, dtype=float))
        lr_future = full_model.predict(future_indices)
        future_values = [max(0, round(float(v))) for v in lr_future]
    else:
        future_values = [max(0, int(v)) for v in naive_future]

    forecast = []
    current = monthly[-1]["month"]
    for value in future_values:
        current = _next_month(current)
        forecast.append({"month": current, "spend_cents": value})

    return {
        "historical": monthly,
        "forecast": forecast,
        "evaluation": {
            "holdout_month": monthly[-1]["month"] if n >= 3 else None,
            "actual_cents": spends[-1] if n >= 3 else None,
            "baseline_predicted_cents": round(baseline_pred) if baseline_pred is not None else None,
            "model_predicted_cents": round(model_pred) if model_pred is not None else None,
            "baseline_mae_cents": round(baseline_mae, 2) if baseline_mae is not None else None,
            "model_mae_cents": round(model_mae, 2) if model_mae is not None else None,
            "chosen_model": chosen,
        },
    }
