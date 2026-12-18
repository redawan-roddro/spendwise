import tempfile
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, File, UploadFile

from app.db import get_connection, init_db
from app.ingestion.csv_importer import import_csv

router = APIRouter(prefix="/api/transactions", tags=["transactions"])


@router.get("")
def list_transactions(limit: int = 100):
    init_db()
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, date, description, amount_cents, currency, category, source_file
            FROM transactions
            ORDER BY date DESC, id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@router.post("/import")
async def import_transactions(file: Annotated[UploadFile, File()]):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        return {"error": "Please upload a .csv file"}

    content = await file.read()
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            delete=False, suffix=".csv", mode="wb"
        ) as tmp:
            tmp.write(content)
            tmp_path = Path(tmp.name)

        result = import_csv(tmp_path)
        return {"filename": file.filename, **result}
    finally:
        if tmp_path and tmp_path.exists():
            tmp_path.unlink()
