"""Centralized application configuration.

All runtime configuration flows through a single :class:`Settings` object,
loaded from environment variables (and a local ``.env`` in development).
Never hardcode secrets; see ``.env.example`` for the full list of keys.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Repo root = two levels up from this file (backend/app/config.py -> repo root).
BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
# Built React assets are copied here for single-container serving (see Dockerfile).
STATIC_DIR = BACKEND_DIR / "app" / "static"


class Settings(BaseSettings):
    """Strongly-typed application settings sourced from the environment."""

    model_config = SettingsConfigDict(
        # Load a local .env in dev; in Cloud Run the env vars are already present.
        env_file=(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---- App ----
    app_name: str = "Kamal"
    app_env: str = "development"
    port: int = 8000
    log_level: str = "INFO"
    demo_mode: bool = True

    # ---- Security ----
    secret_key: str = "dev-insecure-secret-change-me"
    token_encryption_key: str = ""  # Fernet key; if empty, tokens stored unencrypted (dev only)

    # ---- Gemini (the product's brain) ----
    gemini_api_key: str = ""
    gemini_fast_model: str = "gemini-2.5-flash"
    gemini_pro_model: str = "gemini-2.5-pro"

    # ---- Google Cloud / OAuth ----
    google_cloud_project: str = ""
    google_oauth_client_id: str = ""
    google_oauth_client_secret: str = ""
    oauth_redirect_uri: str = "http://localhost:8000/api/auth/callback"
    frontend_origin: str = "http://localhost:5173"

    # ---- State store ----
    store_backend: str = "memory"  # "memory" | "firestore"
    google_application_credentials: str = ""

    # ---- Derived helpers ----
    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key)

    @property
    def oauth_configured(self) -> bool:
        return bool(self.google_oauth_client_id and self.google_oauth_client_secret)

    @property
    def firestore_enabled(self) -> bool:
        return self.store_backend.lower() == "firestore"


@lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance (loaded once per process)."""
    return Settings()


# Module-level convenience handle.
settings = get_settings()
