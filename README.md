# spendwise

Personal finance intelligence platform: ingest bank CSVs, deduplicate transactions, categorize spending, forecast monthly cashflow, and detect anomalies.

## Status
Week 0 — project scaffold.

## Stack
- Python 3.14
- FastAPI + Jinja2 + Chart.js
- SQLite (MVP)
- scikit-learn (upcoming)
- pytest + ruff + GitHub Actions

## Local setup
1. python -m venv .venv
2. .\.venv\Scripts\Activate.ps1
3. pip install -r requirements.txt
4. uvicorn app.main:app --reload
5. Open http://127.0.0.1:8000
