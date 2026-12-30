from collections import defaultdict
from datetime import date
from statistics import median
from typing import Any

from app.db import get_connection, init_db

DUPLICATE_WINDOW_DAYS = 3
LARGE_CHARGE_MULTIPLIER = 3.0
MIN_CATEGORY_SAMPLES = 3


def _parse_iso(d: str) -> date:
    return date.fromisoformat(d)


def detect_anomalies(db_path: Any = None) -> list[dict[str, Any]]:
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT id, date, description, amount_cents, currency, category
            FROM transactions
            ORDER BY date ASC, id ASC
            """
        ).fetchall()
    finally:
        conn.close()

    txns = [dict(r) for r in rows]
    anomalies: list[dict[str, Any]] = []

    # Rule 1: large charges relative to category median
    spends_by_cat: dict[str, list[int]] = defaultdict(list)
    for t in txns:
        if t["amount_cents"] < 0:
            spends_by_cat[t["category"]].append(-t["amount_cents"])

    cat_medians = {
        cat: median(vals)
        for cat, vals in spends_by_cat.items()
        if len(vals) >= MIN_CATEGORY_SAMPLES
    }

    for t in txns:
        if t["amount_cents"] >= 0:
            continue
        med = cat_medians.get(t["category"])
        if med is None or med <= 0:
            continue
        abs_amount = -t["amount_cents"]
        if abs_amount > med * LARGE_CHARGE_MULTIPLIER:
            anomalies.append(
                {
                    "type": "large_charge",
                    "transaction_id": t["id"],
                    "date": t["date"],
                    "description": t["description"],
                    "amount_cents": t["amount_cents"],
                    "category": t["category"],
                    "reason": f"{abs_amount / med:.1f}x category median ({med} cents)",
                }
            )

    # Rule 2: near-duplicate charges (same description+amount within N days)
    seen: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for t in txns:
        if t["amount_cents"] >= 0:
            continue
        key = (t["description"].strip().lower(), t["amount_cents"])
        for prev in seen[key]:
            delta = (_parse_iso(t["date"]) - _parse_iso(prev["date"])).days
            if 0 <= delta <= DUPLICATE_WINDOW_DAYS:
                anomalies.append(
                    {
                        "type": "possible_duplicate",
                        "transaction_id": t["id"],
                        "date": t["date"],
                        "description": t["description"],
                        "amount_cents": t["amount_cents"],
                        "category": t["category"],
                        "reason": f"matches transaction #{prev['id']} on {prev['date']} ({delta} day(s) apart)",
                    }
                )
                break
        seen[key].append(t)

    return anomalies
