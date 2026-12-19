from fastapi import APIRouter

from app.db import get_connection, init_db

router = APIRouter(prefix="/api/summary", tags=["summary"])


@router.get("")
def get_summary():
    init_db()
    conn = get_connection()
    try:
        totals = conn.execute(
            """
            SELECT
                COUNT(*) AS transaction_count,
                COALESCE(SUM(amount_cents), 0) AS net_cents,
                COALESCE(SUM(CASE WHEN amount_cents < 0 THEN -amount_cents ELSE 0 END), 0) AS total_spend_cents,
                COALESCE(SUM(CASE WHEN amount_cents > 0 THEN amount_cents ELSE 0 END), 0) AS total_income_cents
            FROM transactions
            """
        ).fetchone()

        monthly_rows = conn.execute(
            """
            SELECT
                substr(date, 1, 7) AS month,
                COALESCE(SUM(CASE WHEN amount_cents < 0 THEN -amount_cents ELSE 0 END), 0) AS spend_cents,
                COALESCE(SUM(CASE WHEN amount_cents > 0 THEN amount_cents ELSE 0 END), 0) AS income_cents
            FROM transactions
            GROUP BY month
            ORDER BY month ASC
            """
        ).fetchall()

        category_rows = conn.execute(
            """
            SELECT category, COALESCE(SUM(-amount_cents), 0) AS spend_cents
            FROM transactions
            WHERE amount_cents < 0
            GROUP BY category
            ORDER BY spend_cents DESC
            """
        ).fetchall()

        return {
            "transaction_count": totals["transaction_count"],
            "net_cents": totals["net_cents"],
            "total_spend_cents": totals["total_spend_cents"],
            "total_income_cents": totals["total_income_cents"],
            "monthly": [dict(row) for row in monthly_rows],
            "by_category": [dict(row) for row in category_rows],
        }
    finally:
        conn.close()
