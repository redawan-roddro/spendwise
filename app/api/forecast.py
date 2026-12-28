from fastapi import APIRouter

from app.ml.forecaster import forecast_spending, get_monthly_spend

router = APIRouter(prefix="/api/forecast", tags=["forecast"])


@router.get("")
def get_forecast(horizon: int = 3):
    if horizon < 1 or horizon > 12:
        return {"error": "horizon must be between 1 and 12"}

    monthly = get_monthly_spend()
    return forecast_spending(monthly, horizon=horizon)
