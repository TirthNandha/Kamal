"""Shared Google Gemini client and model selection.

We use two models from the Gemini 2.5 family:
- ``fast`` (gemini-2.5-flash) for tight agent loops, extraction, scoring rationale.
- ``pro``  (gemini-2.5-pro)   for heavy planning and high-quality draft generation.

Google technology: Google Gemini API via the ``google-genai`` SDK.
"""

from __future__ import annotations

from typing import Literal

from app.config import settings
from app.logging_config import get_logger

log = get_logger("gemini.client")

ModelTier = Literal["fast", "pro"]

# Cached singletons.
_client = None  # type: ignore[var-annotated]


class GeminiNotConfigured(RuntimeError):
    """Raised when a Gemini call is attempted without an API key configured."""


def gemini_available() -> bool:
    """True if a Gemini API key is configured."""
    return settings.gemini_configured


def get_client():
    """Return a shared ``google.genai.Client``.

    Raises :class:`GeminiNotConfigured` if no API key is set, so callers can
    degrade gracefully (e.g. fall back to seeded demo output).
    """
    global _client
    if not settings.gemini_configured:
        raise GeminiNotConfigured(
            "GEMINI_API_KEY is not set. Add it to .env (local) or Cloud Run env (prod)."
        )
    if _client is None:
        from google import genai  # lazy import

        _client = genai.Client(api_key=settings.gemini_api_key)
        log.info("Gemini client initialized.")
    return _client


def model_name(tier: ModelTier = "fast") -> str:
    """Resolve a model tier to a concrete model id from settings."""
    return settings.gemini_pro_model if tier == "pro" else settings.gemini_fast_model
