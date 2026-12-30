from fastapi import APIRouter

from app.ml.anomalies import detect_anomalies

router = APIRouter(prefix="/api/anomalies", tags=["anomalies"])


@router.get("")
def list_anomalies():
    items = detect_anomalies()
    return {"count": len(items), "anomalies": items}
