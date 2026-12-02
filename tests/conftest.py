import pytest

from app.web import store


@pytest.fixture(autouse=True)
def _memory_store(monkeypatch):
    """Every test runs on the in-memory store, even if DATABASE_URL is set in the shell or container.
    The PostgreSQL test opts in with TEST_DATABASE_URL (a throwaway database)."""
    monkeypatch.setattr(store, "_DB_URL", None)
    store.reset()
    yield
    store.reset()
