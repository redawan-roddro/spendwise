from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "web" / "templates"))

app = FastAPI(title="spendwise", version="0.1.0")

app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "web" / "static")),
    name="static",
)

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
