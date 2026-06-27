"""Authorized Google Workspace service clients.

Builds Gmail / Calendar / Tasks / Drive clients from a user's stored OAuth
credentials. Each builder returns ``None`` if the user hasn't connected a Google
account, so callers (tools/agents) can degrade to demo data cleanly.

Google APIs: Gmail, Google Calendar, Google Tasks, Google Drive.
"""

from __future__ import annotations

from typing import Any

from app.google.oauth import load_credentials
from app.logging_config import get_logger

log = get_logger("google.services")


def _build(api: str, version: str, credentials) -> Any:
    from googleapiclient.discovery import build

    return build(api, version, credentials=credentials, cache_discovery=False)


def is_connected(user_id: str) -> bool:
    """True if the user has usable stored Google credentials."""
    try:
        return load_credentials(user_id) is not None
    except Exception as exc:  # noqa: BLE001 - treat any creds error as "not connected"
        log.warning("credential check failed for %s: %s", user_id, exc)
        return False


def gmail_service(user_id: str):
    creds = load_credentials(user_id)
    return _build("gmail", "v1", creds) if creds else None


def calendar_service(user_id: str):
    creds = load_credentials(user_id)
    return _build("calendar", "v3", creds) if creds else None


def tasks_service(user_id: str):
    creds = load_credentials(user_id)
    return _build("tasks", "v1", creds) if creds else None


def drive_service(user_id: str):
    creds = load_credentials(user_id)
    return _build("drive", "v3", creds) if creds else None
