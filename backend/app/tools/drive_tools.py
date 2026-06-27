"""Google Drive tool: file a generated deliverable as a Doc.

Uploads plain text as a Google Doc (converted on upload). Side-effectful;
demo-simulated when offline. Uses the drive.file scope (only app-created files).

Google API: Google Drive.
"""

from __future__ import annotations

import io

from app.google.services import drive_service
from app.logging_config import get_logger
from app.models import User

log = get_logger("tools.drive")


def save_to_drive(user: User, *, name: str, content: str) -> dict:
    """Save text content to Drive as a Google Doc. Simulates in demo mode."""
    service = drive_service(user.id)
    if service is None:
        log.info("save_to_drive[demo] %s (%d chars)", name, len(content))
        return {"simulated": True, "name": name, "status": "would_save"}

    from googleapiclient.http import MediaIoBaseUpload

    metadata = {"name": name, "mimeType": "application/vnd.google-apps.document"}
    media = MediaIoBaseUpload(io.BytesIO(content.encode("utf-8")), mimetype="text/plain", resumable=False)
    created = (
        service.files()
        .create(body=metadata, media_body=media, fields="id,webViewLink")
        .execute()
    )
    log.info("save_to_drive[google] %s -> %s", name, created.get("id"))
    return {
        "simulated": False,
        "name": name,
        "id": created.get("id"),
        "webViewLink": created.get("webViewLink"),
        "status": "saved",
    }
