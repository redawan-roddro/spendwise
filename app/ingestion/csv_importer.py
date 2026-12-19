import csv
import hashlib
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from app.db import get_connection, init_db
from app.ml.categorizer import categorize_description

SUPPORTED_DATE_FORMATS = (
    "%Y-%m-%d",
    "%m/%d/%Y",
    "%d/%m/%Y",
    "%Y/%m/%d",
)

AMOUNT_CLEAN_RE = re.compile(r"[^\d\.\-()]")


def parse_date(raw: str) -> str:
    text = raw.strip()
    for fmt in SUPPORTED_DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    raise ValueError(f"Unsupported date format: {raw!r}")


def parse_amount_to_cents(raw: str) -> int:
    text = raw.strip()
    if not text:
        raise ValueError("Empty amount")

    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1]

    cleaned = AMOUNT_CLEAN_RE.sub("", text)
    if not cleaned or cleaned in {"-", "."}:
        raise ValueError(f"Invalid amount: {raw!r}")

    try:
        value = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid amount: {raw!r}") from exc

    if negative:
        value = -abs(value)

    return int((value * 100).to_integral_value())


def normalize_description(description: str) -> str:
    return " ".join(description.strip().lower().split())


def compute_dedupe_hash(date_iso: str, description: str, amount_cents: int, currency: str) -> str:
    payload = f"{date_iso}|{normalize_description(description)}|{amount_cents}|{currency.upper()}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def import_csv(csv_path: Path | str, db_path: Path | str | None = None) -> dict:
    init_db(db_path)
    conn = get_connection(db_path)
    path = Path(csv_path)

    total = 0
    imported = 0
    duplicates = 0
    invalid = 0

    try:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames:
                raise ValueError("CSV has no header row")

            headers = {h.strip().lower(): h for h in reader.fieldnames if h}
            required = {"date", "description", "amount"}
            missing = required - set(headers.keys())
            if missing:
                raise ValueError(f"Missing required columns: {sorted(missing)}")

            with conn:
                for row in reader:
                    total += 1
                    try:
                        raw_date = row[headers["date"]]
                        raw_desc = row[headers["description"]]
                        raw_amount = row[headers["amount"]]
                        raw_currency = row.get(headers.get("currency", ""), "USD") or "USD"

                        date_iso = parse_date(raw_date)
                        amount_cents = parse_amount_to_cents(raw_amount)
                        currency = raw_currency.strip().upper() or "USD"
                        description = " ".join(raw_desc.strip().split())

                        if not description:
                            raise ValueError("Empty description")

                        category = categorize_description(description, amount_cents)
                        dedupe_hash = compute_dedupe_hash(
                            date_iso, description, amount_cents, currency
                        )

                        cur = conn.execute(
                            """
                            INSERT OR IGNORE INTO transactions
                                (date, description, amount_cents, currency, category, source_file, dedupe_hash)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                date_iso,
                                description,
                                amount_cents,
                                currency,
                                category,
                                path.name,
                                dedupe_hash,
                            ),
                        )
                        if cur.rowcount == 1:
                            imported += 1
                        else:
                            duplicates += 1
                    except ValueError:
                        invalid += 1
    finally:
        conn.close()

    return {
        "total": total,
        "imported": imported,
        "duplicates": duplicates,
        "invalid": invalid,
    }
