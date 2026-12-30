# spendwise

Personal finance intelligence platform: ingest bank CSVs, deduplicate transactions, categorize spending, forecast monthly cashflow, and detect anomalies.

Built to demonstrate backend engineering, data ingestion, applied ML, automated testing, CI, and clear engineering trade-offs.

## Features

- **Multi-format CSV ingestion** with validation, date parsing, and deterministic deduplication
- **Integer cents storage** to avoid floating-point money bugs
- **Rule-based transaction categorization** (income, groceries, dining, subscriptions, transport, utilities, shopping)
- **Analytics & dashboard** with Chart.js (cashflow, spend by category, recent transactions)
- **Spending forecasting** comparing a naive baseline vs linear regression using MAE
- **Anomaly detection**: unusually large category charges + near-duplicate charges
- **REST API** with interactive OpenAPI docs at `/docs`
- **Automated test suite** (20 tests) + Ruff linting + GitHub Actions CI

## Architecture

```mermaid
flowchart LR
    CSV[Bank CSV] --> Ingestion[csv_importer.py]
    Ingestion --> DB[(SQLite)]
    DB --> Summary[Summary API]
    DB --> Forecast[Forecaster ML]
    DB --> Anomalies[Anomaly Detector]
    Summary --> UI[Dashboard UI]
    Forecast --> UI
    Anomalies --> UI

    ```

### Project Structure

```text
spendwise/
  app/
    api/            # FastAPI routers (transactions, summary, forecast, anomalies)
    ingestion/      # CSV parsing, validation, deduplication
    ml/             # Categorizer, forecaster, anomaly detector
    web/            # Jinja2 templates + static CSS/JS (Chart.js dashboard)
    db.py           # SQLite schema and connection helpers
    main.py         # FastAPI application entry point
  tests/            # pytest unit and API tests
  docs/adr/         # Architecture Decision Records
  sample_data/      # Sample bank CSV files (single + 5-month)
  JUDGMENT_LOG.md   # AI engineering judgment log
```

## Tech Stack

- Python 3.14 (CI runs on 3.12)
- FastAPI + Uvicorn
- Jinja2 + Chart.js
- SQLite
- scikit-learn / NumPy
- pytest, Ruff, GitHub Actions

## Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open:
- Dashboard: `http://127.0.0.1:8000`
- API Docs: `http://127.0.0.1:8000/docs`

Upload `sample_data/sample_multi_month.csv` in the dashboard to see the full experience (38 transactions, forecast evaluation, 2 detected anomalies).

## API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Service health check |
| GET | `/api/transactions?limit=100` | List recent transactions |
| POST | `/api/transactions/import` | Upload a bank CSV file |
| GET | `/api/summary` | Totals, monthly series, category breakdown |
| GET | `/api/forecast?horizon=3` | Spending forecast with MAE evaluation |
| GET | `/api/anomalies` | Detected large charges and possible duplicates |

## Machine Learning & Evaluation

- **Categorization**: transparent keyword rules in `app/ml/categorizer.py` as a strong deterministic baseline.
- **Forecasting**: evaluates the last month as a holdout. Compares:
  - Naive baseline (last month's spend)
  - Linear regression on month index
  - Selects whichever has lower MAE and forecasts the requested horizon (clamped at 0).
- **Anomaly Detection**:
  - `large_charge`: spend > 3x category median (with at least 3 samples in that category)
  - `possible_duplicate`: same normalized description + amount within 3 days

## Testing & Quality

```powershell
pytest -q
ruff check .
```

Both run automatically in `.github/workflows/ci.yml` on push and pull request.

## Design Decisions

See `docs/adr/` and `JUDGMENT_LOG.md` for details on storage choices, integer cents, baseline-first ML, and rule-based anomaly detection.