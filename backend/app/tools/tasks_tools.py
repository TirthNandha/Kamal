"""Google Tasks tool: create a task (side-effectful; demo-simulated when offline).

Google API: Google Tasks.
"""

from __future__ import annotations

from app.google.services import tasks_service
from app.logging_config import get_logger
from app.models import User

log = get_logger("tools.tasks")


def create_task(user: User, *, title: str, notes: str = "", due: str | None = None) -> dict:
    """Create a Google Task. Simulates the call in demo mode."""
    service = tasks_service(user.id)
    if service is None:
        log.info("create_task[demo] %s", title)
        return {"simulated": True, "title": title, "status": "would_create"}
    body = {"title": title, "notes": notes}
    if due:
        body["due"] = due  # RFC3339 timestamp
    created = service.tasks().insert(tasklist="@default", body=body).execute()
    log.info("create_task[google] %s -> %s", title, created.get("id"))
    return {"simulated": False, "title": title, "id": created.get("id"), "status": "created"}
