"""Persist extraction results to SQLite and export to CSV."""
from __future__ import annotations

import csv
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel

DDL = """
CREATE TABLE IF NOT EXISTS extractions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    source      TEXT NOT NULL,
    schema      TEXT NOT NULL,
    data        TEXT NOT NULL,
    attempts    INTEGER NOT NULL,
    created_at  TEXT NOT NULL
)
"""


class Store:
    def __init__(self, db_path: str | Path = "docflow.db"):
        self.conn = sqlite3.connect(str(db_path))
        self.conn.execute(DDL)

    def save(self, source: str, schema_name: str, data: BaseModel, attempts: int) -> int:
        cur = self.conn.execute(
            "INSERT INTO extractions (source, schema, data, attempts, created_at) VALUES (?, ?, ?, ?, ?)",
            (source, schema_name, data.model_dump_json(), attempts, datetime.now(timezone.utc).isoformat()),
        )
        self.conn.commit()
        return cur.lastrowid

    def all(self, schema_name: str) -> list[dict]:
        rows = self.conn.execute(
            "SELECT source, data FROM extractions WHERE schema = ? ORDER BY id", (schema_name,)
        ).fetchall()
        return [{"source": src, **json.loads(data)} for src, data in rows]

    def export_csv(self, schema_name: str, out_path: str | Path) -> int:
        records = [_flatten(r) for r in self.all(schema_name)]
        if not records:
            return 0
        fields = sorted({k for r in records for k in r}, key=lambda k: (k != "source", k))
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(records)
        return len(records)


def _flatten(record: dict) -> dict:
    """Lists/dicts (e.g. invoice line items) are stored as JSON strings in the CSV."""
    return {k: json.dumps(v) if isinstance(v, (list, dict)) else v for k, v in record.items()}
