# ADR 0002: Data Storage, Forecasting, and Anomaly Decisions

## Context
spendwise needs reliable money handling, idempotent imports, transparent ML baselines, and explainable anomaly alerts without requiring large datasets or external services.

## Decisions

### 1. Money as integer cents
- Store `amount_cents INTEGER` instead of floating-point values.
- Avoids rounding drift in totals, charts, and forecast outputs.

### 2. Deterministic deduplication
- Compute SHA-256 over `date | normalized description | amount_cents | currency`.
- Enforce `UNIQUE(dedupe_hash)` in SQLite and use `INSERT OR IGNORE`.
- Re-importing the same or overlapping CSV files is idempotent.

### 3. Per-row CSV validation
- Skip malformed rows and return counts (`total`, `imported`, `duplicates`, `invalid`).
- Prefer partial ingestion with explicit reporting over rejecting an entire bank export.

### 4. Rule-based categorization for MVP
- Keyword rules in `app/ml/categorizer.py`, with positive amounts falling back to `income`.
- Zero cold-start problem and fully testable; can later be upgraded to an ML classifier trained on user corrections.

### 5. Baseline-first forecasting
- Hold out the most recent month and compare:
  - Naive baseline (previous month spend)
  - Linear regression on month index
- Choose whichever has lower MAE; fall back to naive when fewer than 3 months exist.
- Clamp negative predictions to 0 cents and expose MAE metrics in the API/dashboard.

### 6. Explainable anomaly detection
- `large_charge`: spend > 3x category median (requires at least 3 samples in category).
- `possible_duplicate`: same normalized description and amount within 3 days.
- Median is robust to outliers; rules are explainable in the UI. Isolation Forest is deferred until more transaction volume exists.

## Consequences
- Simple, dependency-light implementation suitable for local and CI runs.
- Clear upgrade path: swap rules for ML classifier, add more anomaly models once data grows.
