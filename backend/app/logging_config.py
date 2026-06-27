"""Structured logging setup.

Every agent decision and side-effectful action is logged through the standard
``logging`` module. In production (Cloud Run) we emit single-line JSON so logs
are queryable in Cloud Logging; locally we emit a readable console format.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone

from app.config import settings


class JsonFormatter(logging.Formatter):
    """Render log records as single-line JSON for Cloud Logging."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "time": datetime.now(timezone.utc).isoformat(),
            "severity": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        # Attach any structured extras passed via logger.info(..., extra={"extra": {...}}).
        extra = getattr(record, "extra", None)
        if isinstance(extra, dict):
            payload.update(extra)
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def configure_logging() -> None:
    """Configure the root logger once, based on environment."""
    root = logging.getLogger()
    root.setLevel(settings.log_level.upper())

    # Clear any pre-existing handlers (e.g. from uvicorn reload) to avoid dupes.
    for handler in list(root.handlers):
        root.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)
    if settings.is_production:
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("%(asctime)s  %(levelname)-7s  %(name)s  %(message)s")
        )
    root.addHandler(handler)

    # Quiet noisy third-party loggers.
    for noisy in ("httpx", "google_genai", "googleapiclient.discovery_cache"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Return a namespaced logger (e.g. ``get_logger("agent.watcher")``)."""
    return logging.getLogger(name)
