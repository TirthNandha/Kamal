"""State store factory.

Returns a process-wide singleton :class:`Store`, choosing the backend from
``STORE_BACKEND`` (``memory`` or ``firestore``). If Firestore is requested but
its dependency/credentials are unavailable, we fall back to the in-memory store
and log a warning so local dev and the demo never break.
"""

from __future__ import annotations

from app.config import settings
from app.logging_config import get_logger
from app.store.base import Store
from app.store.memory_store import MemoryStore

log = get_logger("store")

_store: Store | None = None


def get_store() -> Store:
    """Return the shared :class:`Store` instance, constructing it on first use."""
    global _store
    if _store is not None:
        return _store

    if settings.firestore_enabled:
        try:
            from app.store.firestore_store import FirestoreStore

            _store = FirestoreStore()
            log.info("Using Firestore state store.")
            return _store
        except Exception as exc:  # pragma: no cover - depends on GCP env
            log.warning("Firestore unavailable (%s); falling back to in-memory store.", exc)

    _store = MemoryStore()
    log.info("Using in-memory state store.")
    return _store


def reset_store() -> None:
    """Drop the cached store (used by tests to isolate state)."""
    global _store
    _store = None
