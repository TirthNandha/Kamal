"""Meta + health routes.

``/api/health`` is the Cloud Run liveness probe. ``/api/meta`` tells the frontend
which capabilities are configured (Gemini key present, OAuth set up, demo mode),
so the cockpit can show accurate connection status without leaking secrets.
"""

from __future__ import annotations

from fastapi import APIRouter

from app import __version__
from app.config import settings
from app.gemini.client import gemini_available

router = APIRouter(tags=["meta"])


@router.get("/health")
def health() -> dict:
    """Liveness probe. Returns 200 as long as the process is up."""
    return {"status": "ok", "app": settings.app_name, "version": __version__}


@router.get("/meta")
def meta() -> dict:
    """Non-secret capability + status snapshot for the frontend."""
    return {
        "app_name": settings.app_name,
        "version": __version__,
        "env": settings.app_env,
        "demo_mode": settings.demo_mode,
        "gemini_configured": gemini_available(),
        "oauth_configured": settings.oauth_configured,
        "store_backend": settings.store_backend,
    }
