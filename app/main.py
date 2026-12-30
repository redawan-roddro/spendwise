from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.anomalies import router as anomalies_router
from app.api.forecast import router as forecast_router
from app.api.summary import router as summary_router
from app.api.transactions import router as transactions_router

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "web" / "templates"))

app = FastAPI(title="spendwise", version="0.1.0")

app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "web" / "static")),
    name="static",
)

app.include_router(transactions_router)
app.include_router(summary_router)
app.include_router(forecast_router)
app.include_router(anomalies_router)


@app.get("/health", tags=["system"])
def health() -> dict:
    return {"status": "ok", "service": "spendwise", "version": "0.1.0"}


@app.get("/", response_class=HTMLResponse, tags=["web"])
def index(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"title": "spendwise"},
    )
