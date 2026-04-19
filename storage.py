from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_DB_PATH = "messages.db"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def get_conn(db_path: str = DEFAULT_DB_PATH):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        yield conn
    finally:
        conn.close()


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS inbound_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                wa_message_id TEXT,
                wa_from TEXT,
                wa_to TEXT,
                profile_name TEXT,
                message_type TEXT,
                message_body TEXT,
                raw_json TEXT,
                received_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def insert_inbound_message(payload: dict[str, Any], db_path: str = DEFAULT_DB_PATH) -> None:
    init_db(db_path)

    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO inbound_messages (
                wa_message_id,
                wa_from,
                wa_to,
                profile_name,
                message_type,
                message_body,
                raw_json,
                received_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.get("wa_message_id"),
                payload.get("wa_from"),
                payload.get("wa_to"),
                payload.get("profile_name"),
                payload.get("message_type"),
                payload.get("message_body"),
                payload.get("raw_json"),
                utc_now_iso(),
            ),
        )
        conn.commit()


def fetch_messages(limit: int = 200, db_path: str = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    init_db(db_path)

    with get_conn(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT
                id,
                wa_message_id,
                wa_from,
                wa_to,
                profile_name,
                message_type,
                message_body,
                received_at
            FROM inbound_messages
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [dict(row) for row in rows]
