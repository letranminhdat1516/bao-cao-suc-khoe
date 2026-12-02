"""Where the current batch, doctor approvals and AI narratives live.

Default: in memory (one process, lost on restart). If DATABASE_URL is set, everything is also
written to PostgreSQL as jsonb in one key/value table, so it survives a restart (docker compose).
"""
from __future__ import annotations

import json
import logging
import os
import threading

from app.rules.models import Batch, Record
from app.web.serialize import batch_from_dict, batch_to_dict

log = logging.getLogger("app.store")
_lock = threading.Lock()
_batch: Batch | None = None
_narr: dict[str, str] = {}
_DB_URL = os.environ.get("DATABASE_URL")
_loaded = False


def _conn():
    import psycopg  # only needed when DATABASE_URL is set
    return psycopg.connect(_DB_URL, autocommit=True)


def _db_init_and_load() -> None:
    """Create the table and load saved state once (called lazily under the lock)."""
    global _loaded, _batch
    if _loaded or not _DB_URL:
        _loaded = True
        return
    with _conn() as c:
        c.execute("CREATE TABLE IF NOT EXISTS app_kv (key text PRIMARY KEY, value jsonb NOT NULL)")
        for key, value in c.execute("SELECT key, value FROM app_kv").fetchall():
            if key == "batch":
                _batch = batch_from_dict(value)
            elif key.startswith("narr:"):
                _narr[key[5:]] = value["text"]
    _loaded = True
    log.info("store: PostgreSQL, %s", "có lô dữ liệu" if _batch else "chưa có lô")


def _db_put(key: str, value: dict) -> None:
    if not _DB_URL:
        return
    with _conn() as c:
        c.execute("INSERT INTO app_kv (key, value) VALUES (%s, %s::jsonb) "
                  "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value", (key, json.dumps(value)))


def backend() -> str:
    return "postgresql" if _DB_URL else "memory"


def get_batch() -> Batch | None:
    with _lock:
        _db_init_and_load()
        return _batch


def set_batch(b: Batch) -> None:
    global _batch
    with _lock:
        _db_init_and_load()
        _batch = b
        _db_put("batch", batch_to_dict(b))


def find(code: str, date: str) -> Record | None:
    with _lock:
        _db_init_and_load()
        if _batch is None:
            return None
        for r in _batch.records:
            if r.client_code == code and r.sample_date == date:
                return r
        return None


def approve(code: str, date: str) -> bool:
    """Doctor approval: only a READY record can be approved. Returns True when it is now approved."""
    from app.rules.models import Status
    with _lock:
        _db_init_and_load()
        if _batch is None:
            return False
        for r in _batch.records:
            if r.client_code == code and r.sample_date == date and r.status == Status.READY:
                r.approved = True
                _db_put("batch", batch_to_dict(_batch))
                return True
        return False


def get_narrative(key: str) -> str | None:
    with _lock:
        _db_init_and_load()
        return _narr.get(key)


def set_narrative(key: str, text: str) -> None:
    with _lock:
        _db_init_and_load()
        _narr[key] = text
        _db_put("narr:" + key, {"text": text})


def reset() -> None:
    """Tests only: forget in-memory state (does not touch the database)."""
    global _batch, _loaded
    with _lock:
        _batch = None
        _narr.clear()
        _loaded = False
