"""Shared-file incident claims for offline rehearsal, not Foundry shared storage."""

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Protocol


@dataclass(frozen=True)
class IncidentKey:
    chat_id: str
    incident_id: str
    incident_instance: str


@dataclass(frozen=True)
class AttemptState:
    status: str
    claimed_at: str
    updated_at: str


class IncidentStore(Protocol):
    def claim(self, key: IncidentKey) -> bool:
        """Atomically persist in_flight before returning True to exactly one caller."""
        ...

    def record_outcome(self, key: IncidentKey, status: Literal["sent", "unknown"]) -> None:
        """Finalize a claim without ever releasing it or permitting another attempt."""
        ...


class SQLiteIncidentStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path).resolve()

    def claim(self, key: IncidentKey) -> bool:
        with closing(sqlite3.connect(self.path, timeout=30)) as connection, connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS incident_attempts (
                    chat_id TEXT NOT NULL,
                    incident_id TEXT NOT NULL,
                    incident_instance TEXT NOT NULL,
                    status TEXT NOT NULL CHECK (status IN ('in_flight', 'sent', 'unknown')),
                    claimed_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (chat_id, incident_id, incident_instance)
                )
            """)
            now = datetime.now(timezone.utc).isoformat()
            result = connection.execute("""
                INSERT INTO incident_attempts
                    (chat_id, incident_id, incident_instance, status, claimed_at, updated_at)
                VALUES (?, ?, ?, 'in_flight', ?, ?)
                ON CONFLICT (chat_id, incident_id, incident_instance) DO NOTHING
            """, (key.chat_id, key.incident_id, key.incident_instance, now, now))
            return result.rowcount == 1

    def record_outcome(self, key: IncidentKey, status: Literal["sent", "unknown"]) -> None:
        if status not in ("sent", "unknown"):
            raise ValueError("hlidac invalid outcome")
        with closing(sqlite3.connect(self.path, timeout=30)) as connection, connection:
            result = connection.execute("""
                UPDATE incident_attempts SET status = ?, updated_at = ?
                WHERE chat_id = ? AND incident_id = ? AND incident_instance = ?
                    AND status = 'in_flight'
            """, (
                status, datetime.now(timezone.utc).isoformat(),
                key.chat_id, key.incident_id, key.incident_instance,
            ))
            if result.rowcount != 1:
                raise RuntimeError("hlidac state transition failed; automatic retry disabled")

    def get(self, key: IncidentKey) -> AttemptState | None:
        """Read minimal diagnostics without creating a database or writing state."""
        if not self.path.exists():
            return None
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)) as connection:
            row = connection.execute("""
                SELECT status, claimed_at, updated_at FROM incident_attempts
                WHERE chat_id = ? AND incident_id = ? AND incident_instance = ?
            """, (key.chat_id, key.incident_id, key.incident_instance)).fetchone()
        return AttemptState(*row) if row else None
