"""SQLite document repository. Documents persist; the TF-IDF index is
rebuilt from them on startup, so the index stays a derived structure."""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from .errors import ValidationError

_SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id TEXT PRIMARY KEY,
    title TEXT NOT NULL DEFAULT '',
    text TEXT NOT NULL,
    tags TEXT NOT NULL DEFAULT '[]',
    updated_at TEXT NOT NULL
);
"""


class DocumentRepository:
    def __init__(self, db_path):
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.executescript(_SCHEMA)
            self._conn.commit()

    @staticmethod
    def _row(row):
        return {"doc_id": row["doc_id"], "title": row["title"],
                "text": row["text"], "tags": json.loads(row["tags"]),
                "updated_at": row["updated_at"]}

    def upsert(self, doc_id, text, title="", tags=()):
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            existed = self._conn.execute(
                "SELECT 1 FROM documents WHERE doc_id=?", (doc_id,)).fetchone()
            self._conn.execute(
                "INSERT INTO documents(doc_id,title,text,tags,updated_at)"
                " VALUES (?,?,?,?,?) ON CONFLICT(doc_id) DO UPDATE SET"
                " title=excluded.title, text=excluded.text, tags=excluded.tags,"
                " updated_at=excluded.updated_at",
                (doc_id, title, text, json.dumps(list(tags)), now))
            self._conn.commit()
        return not existed  # True when newly created

    def get(self, doc_id):
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM documents WHERE doc_id=?", (doc_id,)).fetchone()
        return self._row(row) if row else None

    def delete(self, doc_id):
        with self._lock:
            cur = self._conn.execute(
                "DELETE FROM documents WHERE doc_id=?", (doc_id,))
            self._conn.commit()
            return cur.rowcount > 0

    def list(self, limit=50, offset=0, query=None, tag=None):
        if limit < 1 or limit > 500:
            raise ValidationError("limit must be between 1 and 500")
        if offset < 0:
            raise ValidationError("offset cannot be negative")
        where, params = [], []
        if query:
            where.append("(doc_id LIKE ? OR title LIKE ? OR text LIKE ?)")
            params += [f"%{query}%"] * 3
        clause = (" WHERE " + " AND ".join(where)) if where else ""
        with self._lock:
            rows = [self._row(r) for r in self._conn.execute(
                f"SELECT * FROM documents{clause} ORDER BY doc_id", params)]
        if tag:  # tags are JSON; filter in Python at this scale, honestly
            rows = [r for r in rows if tag in r["tags"]]
        return {"items": rows[offset:offset + limit], "total": len(rows),
                "limit": limit, "offset": offset}

    def all(self):
        return self.list(limit=500)["items"] if self.count() <= 500 else \
            [self._row(r) for r in self._conn.execute(
                "SELECT * FROM documents ORDER BY doc_id")]

    def count(self):
        with self._lock:
            return self._conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]

    def close(self):
        with self._lock:
            self._conn.close()
