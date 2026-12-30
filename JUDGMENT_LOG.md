# AI Judgment Log

Record places where an AI assistant offered multiple approaches, which one you chose, and why.

## Week 0 — Tech stack
- Options considered:
  - FastAPI + Jinja2 + Chart.js (chosen)
  - Streamlit
  - React + separate API
- Decision: FastAPI + Jinja2 + Chart.js
- Why: keeps everything in Python, no Node build step, still demonstrates real backend/API/frontend engineering.

## Week 1 — Money storage & deduplication
- Options considered for money:
  - `float` (easy, but rounding errors)
  - `Decimal` strings
  - `INTEGER` cents (chosen)
- Decision: Store `amount_cents` as integer.
- Why: exact arithmetic, simple SQL `SUM`, avoids floating-point drift on totals and forecasts.
- Deduplication decision:
  - Dedupe by row index or file hash? No — breaks when overlapping exports have new rows.
  - Chosen: SHA-256 hash of `date | normalized description | amount_cents | currency` + SQLite `UNIQUE` constraint + `INSERT OR IGNORE`.
- Why: idempotent re-imports, tolerates different CSV formats and casing/whitespace.

## Week 1 — CSV ingestion trade-offs
- Options considered:
  - Strict schema (reject whole file on one bad row)
  - Lenient per-row parsing with counts (chosen)
- Decision: Parse row-by-row; count `total`, `imported`, `duplicates`, `invalid`; skip invalid rows.
- Why: real bank exports often contain 1–2 malformed lines; partial ingestion with explicit reporting is more useful than failing the entire file.
- Date parsing: tried multiple explicit formats (`YYYY-MM-DD`, `MM/DD/YYYY`, `DD/MM/YYYY`, `YYYY/MM/DD`) instead of `dateutil` dependency.
- Why: keeps dependencies small and behavior deterministic; ambiguous dates are documented.

## Week 2 — Categorization approach
- Options considered:
  - Pure ML classifier (needs labeled training data we don't have yet)
  - Pure keyword rules (chosen for MVP)
  - Hybrid rules + ML later
- Decision: Deterministic keyword rules with fallback (`income` if positive, else `uncategorized`).
- Why: transparent, testable, zero cold-start problem; can later train an ML classifier on user-corrected labels.
- Trade-off: keyword rules can misfire on ambiguous merchants; documented as future ML upgrade.

## Week 2 — Summary analytics
- Options considered:
  - Compute totals in Python loops
  - Aggregate in SQL with conditional `SUM(CASE WHEN ...)` (chosen)
- Decision: SQL aggregation.
- Why: fewer rows transferred, works well with SQLite indexes, easier to verify via tests.

## Week 3 — Forecasting model selection
- Options considered:
  - Naive last-value baseline
  - Linear regression on month index
  - Random forest / ARIMA (overkill for 3–6 months of data)
- Decision: Compare naive baseline vs linear regression on holdout last month using MAE; select lower MAE; fall back to naive if too few months (<3).
- Why: small data means simple models win; showing an explicit baseline comparison proves the model isn't picked arbitrarily.
- Guardrail: clamp negative forecasts to 0 cents; expose MAE metrics in API/dashboard for transparency.

## Week 4 — Anomaly detection
- Options considered:
  - Z-score / IQR
  - Isolation Forest (needs more data and tuning)
  - Median multiplier + duplicate window (chosen)
- Decision:
  - `large_charge`: > 3x category median, requires >= 3 samples in category.
  - `possible_duplicate`: same normalized description + amount within 3 days.
- Why: median is robust to outliers (a huge charge doesn't distort the baseline), and rule-based anomalies are explainable in the UI. Isolation Forest is premature at 38 transactions.

## Week 4 — Dashboard/API architecture
- Options considered:
  - Server-side rendering with data embedded in HTML
  - Static HTML + JS fetching JSON APIs (chosen)
- Decision: JSON API endpoints + JS dashboard.
- Why: same API powers both `/docs`, tests, and UI; easy to swap frontend later or use API directly.