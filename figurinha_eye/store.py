from __future__ import annotations

import os
import sqlite3
import threading
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "data" / "stickers.sqlite3"


class StickerHistoryStore:
    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path or os.environ.get("FIGURINHA_DB", DEFAULT_DB))
        self._memory_conn: sqlite3.Connection | None = None
        self._lock = threading.Lock()
        if self.path != Path(":memory:"):
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def record_detection(self, detection: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    insert into sticker_history (
                        code, country, number, first_seen_at, last_seen_at,
                        seen_count, best_confidence, source_text
                    )
                    values (?, ?, ?, datetime('now'), datetime('now'), 1, ?, ?)
                    on conflict(code) do update set
                        last_seen_at = datetime('now'),
                        seen_count = seen_count + 1,
                        best_confidence = max(best_confidence, excluded.best_confidence),
                        source_text = excluded.source_text
                    """,
                    (
                        detection["code"],
                        detection["country"],
                        detection["number"],
                        detection["confidence"],
                        detection["text"],
                    ),
                )
                row = conn.execute(
                    "select * from sticker_history where code = ?",
                    (detection["code"],),
                ).fetchone()
        return _row_to_dict(row)

    def list_history(self) -> list[dict[str, Any]]:
        with self._lock:
            with self._connect() as conn:
                rows = conn.execute(
                    """
                    select * from sticker_history
                    order by datetime(last_seen_at) desc, code asc
                    """
                ).fetchall()
        return [_row_to_dict(row) for row in rows]

    def clear(self) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.execute("delete from sticker_history")

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                create table if not exists sticker_history (
                    code text primary key,
                    country text not null,
                    number integer not null,
                    first_seen_at text not null,
                    last_seen_at text not null,
                    seen_count integer not null,
                    best_confidence real not null,
                    source_text text not null
                )
                """
            )

    def _connect(self) -> sqlite3.Connection:
        if self.path == Path(":memory:"):
            if self._memory_conn is None:
                self._memory_conn = sqlite3.connect(":memory:", check_same_thread=False)
                self._memory_conn.row_factory = sqlite3.Row
            return self._memory_conn

        conn = sqlite3.connect(self.path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "code": row["code"],
        "country": row["country"],
        "number": row["number"],
        "firstSeenAt": row["first_seen_at"],
        "lastSeenAt": row["last_seen_at"],
        "seenCount": row["seen_count"],
        "bestConfidence": row["best_confidence"],
        "sourceText": row["source_text"],
    }
