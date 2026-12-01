import threading

from app.rules.models import Batch, Record

_lock = threading.Lock()
_batch: Batch | None = None


def get_batch() -> Batch | None:
    with _lock:
        return _batch


def set_batch(b: Batch) -> None:
    global _batch
    with _lock:
        _batch = b


def find(code: str, date: str) -> Record | None:
    with _lock:
        if _batch is None:
            return None
        for r in _batch.records:
            if r.client_code == code and r.sample_date == date:
                return r
        return None


def reset() -> None:
    global _batch
    with _lock:
        _batch = None
