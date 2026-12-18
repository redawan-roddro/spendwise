# ADR 0001: Initial Tech Stack

## Context
The project needs to satisfy both software engineering and data/ML project criteria while being feasible on Windows with limited weekly time.

## Decision
- Python 3.14
- FastAPI for API and server-side rendering
- Jinja2 + Chart.js for the frontend
- SQLite for MVP storage
- pytest + ruff + GitHub Actions for quality

## Consequences
- No Node.js build pipeline required.
- Data/ML work stays in Python.
- Can migrate storage to PostgreSQL later if needed.
