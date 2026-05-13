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

    def list_collection(self) -> dict[str, Any]:
        from .codes import KNOWN_PREFIXES, normalize_sticker_number, sticker_numbers_for_prefix

        owned = {item["code"]: item for item in self.list_history()}
        groups = []
        for prefix in sorted(KNOWN_PREFIXES):
            numbers = sticker_numbers_for_prefix(prefix)
            stickers = []
            for number in numbers:
                code = f"{prefix} {number}"
                item = owned.get(code)
                seen_count = item["seenCount"] if item else 0
                stickers.append(
                    {
                        "code": code,
                        "country": prefix,
                        "number": 0 if number == "00" else int(number),
                        "displayNumber": number,
                        "owned": item is not None,
                        "repeatCount": max(0, seen_count - 1),
                    }
                )
            owned_count = sum(1 for sticker in stickers if sticker["owned"])
            repeat_count = sum(sticker["repeatCount"] for sticker in stickers)
            groups.append(
                {
                    "country": prefix,
                    "ownedCount": owned_count,
                    "repeatCount": repeat_count,
                    "totalCount": len(numbers),
                    "stickers": stickers,
                }
            )

        return {
            "ownedCount": sum(group["ownedCount"] for group in groups),
            "repeatCount": sum(group["repeatCount"] for group in groups),
            "totalCount": sum(group["totalCount"] for group in groups),
            "groups": groups,
        }

    def seed_from_tracking_app(
        self,
        *,
        missing: dict[str, dict[str, int]],
        repeated: dict[str, dict[str, int]],
        replace: bool = True,
    ) -> dict[str, Any]:
        from .codes import KNOWN_PREFIXES, sticker_numbers_for_prefix

        rows: list[tuple[str, str, int, int, str]] = []
        skipped: list[str] = []
        for prefix in sorted(KNOWN_PREFIXES):
            missing_numbers = set(missing.get(prefix, {}))
            repeated_numbers = repeated.get(prefix, {})
            for number in sticker_numbers_for_prefix(prefix):
                if number in missing_numbers:
                    continue

                repeat_count = repeated_numbers.get(number, 0)
                seen_count = 1 + repeat_count
                numeric_number = 0 if number == "00" else int(number)
                rows.append((f"{prefix} {number}", prefix, numeric_number, seen_count, "seed"))

            for source, values in (("missing", missing.get(prefix, {})), ("repeated", repeated_numbers)):
                for raw_number in values:
                    if not _is_valid_number(prefix, raw_number):
                        skipped.append(f"{source}:{prefix} {raw_number}")

        if replace:
            with self._lock:
                with self._connect() as conn:
                    conn.execute("delete from sticker_history")
                    conn.executemany(
                        """
                        insert into sticker_history (
                            code, country, number, first_seen_at, last_seen_at,
                            seen_count, best_confidence, source_text
                        )
                        values (?, ?, ?, datetime('now'), datetime('now'), ?, 1.0, ?)
                        """,
                        rows,
                    )

        return {
            "ownedCount": len(rows),
            "repeatCount": sum(row[3] - 1 for row in rows),
            "skipped": skipped,
        }

    def adjust_repeats(self, code: str, delta: int) -> dict[str, Any] | None:
        with self._lock:
            with self._connect() as conn:
                row = conn.execute(
                    "select * from sticker_history where code = ?",
                    (code,),
                ).fetchone()
                if row is None:
                    return None

                seen_count = max(1, int(row["seen_count"]) + delta)
                conn.execute(
                    """
                    update sticker_history
                    set seen_count = ?, last_seen_at = datetime('now')
                    where code = ?
                    """,
                    (seen_count, code),
                )
                updated = conn.execute(
                    "select * from sticker_history where code = ?",
                    (code,),
                ).fetchone()
        return _row_to_dict(updated)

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


def _is_valid_number(prefix: str, raw_number: str) -> bool:
    from .codes import normalize_sticker_number

    return normalize_sticker_number(prefix, raw_number) is not None
