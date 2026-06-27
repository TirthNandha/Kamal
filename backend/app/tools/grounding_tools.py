"""Web grounding tool — Gemini answers grounded in Google Search.

Used by the Executor/Negotiator to fetch fresh, cited context (e.g. a recipient's
company, a current best practice) before drafting. Degrades to a plain
(ungrounded) answer or empty result if grounding is unavailable.

Google technology: Gemini grounding with Google Search.
"""

from __future__ import annotations

from app.gemini.client import gemini_available, model_name
from app.gemini.function_calling import generate_content
from app.logging_config import get_logger

log = get_logger("tools.grounding")


def web_grounded_lookup(query: str) -> dict:
    """Return a Google-Search-grounded answer + source links for ``query``."""
    if not gemini_available():
        return {"text": "", "sources": [], "grounded": False}
    from google.genai import types

    config = types.GenerateContentConfig(
        tools=[types.Tool(google_search=types.GoogleSearch())],
        temperature=0.2,
    )
    try:
        resp = generate_content(model=model_name("fast"), contents=query, config=config)
    except Exception as exc:  # noqa: BLE001 - grounding may be unavailable on some keys
        log.warning("grounded lookup failed: %s", exc)
        return {"text": "", "sources": [], "grounded": False}

    sources: list[dict] = []
    try:
        meta = resp.candidates[0].grounding_metadata
        for chunk in (getattr(meta, "grounding_chunks", None) or []):
            web = getattr(chunk, "web", None)
            if web is not None:
                sources.append({"title": getattr(web, "title", ""), "uri": getattr(web, "uri", "")})
    except (AttributeError, IndexError):
        pass

    log.info("grounded lookup '%s' -> %d sources", query[:50], len(sources))
    return {"text": resp.text or "", "sources": sources, "grounded": True}
