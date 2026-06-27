"""FastAPI application entrypoint.

Responsibilities:
1. Configure logging.
2. Expose the JSON API under ``/api/*``.
3. Serve the built React single-page app (the same container serves both, so
   Cloud Run deployment is a single image). The SPA is served only if its build
   output has been copied to ``app/static`` (done in the Docker build).

Run locally:  uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.sessions import SessionMiddleware

from app import __version__
from app.config import STATIC_DIR, settings
from app.logging_config import configure_logging, get_logger
from app.routes import (
    actions_routes,
    agents_routes,
    auth_routes,
    capture_routes,
    commitments_routes,
    demo_routes,
)
from app.routes import meta as meta_routes

configure_logging()
log = get_logger("app.main")


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Startup/shutdown lifecycle (replaces deprecated on_event hooks)."""
    log.info(
        "Starting %s v%s (env=%s, demo_mode=%s, store=%s, gemini=%s, oauth=%s)",
        settings.app_name,
        __version__,
        settings.app_env,
        settings.demo_mode,
        settings.store_backend,
        settings.gemini_configured,
        settings.oauth_configured,
    )
    yield
    log.info("Shutting down %s.", settings.app_name)


app = FastAPI(
    title=f"{settings.app_name} API",
    version=__version__,
    description="An autonomous, escalating chief-of-staff for your commitments.",
    lifespan=lifespan,
)

# Signed session cookie — used by the OAuth flow (state) and to track the session user.
app.add_middleware(SessionMiddleware, secret_key=settings.secret_key, same_site="lax")

# In local dev the Vite dev server runs on a different origin; allow it.
if not settings.is_production:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# ---- API routes (mounted under /api) ----
app.include_router(meta_routes.router, prefix="/api")
app.include_router(auth_routes.router, prefix="/api")
app.include_router(commitments_routes.router, prefix="/api")
app.include_router(capture_routes.router, prefix="/api")
app.include_router(agents_routes.router, prefix="/api")
app.include_router(actions_routes.router, prefix="/api")
app.include_router(demo_routes.router, prefix="/api")


# ---- Static SPA serving (single-container) ----
_INDEX = STATIC_DIR / "index.html"


@app.get("/{full_path:path}", include_in_schema=False)
def serve_spa(full_path: str):
    """Serve built frontend assets, falling back to index.html for client routes.

    Unknown ``/api/*`` paths return a real 404 instead of the SPA shell.
    """
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not found")

    # Serve a real static file if it exists (hashed JS/CSS, favicon, etc.).
    if full_path:
        candidate = (STATIC_DIR / full_path).resolve()
        if STATIC_DIR in candidate.parents and candidate.is_file():
            return FileResponse(candidate)

    if _INDEX.is_file():
        return FileResponse(_INDEX)

    # Frontend not built yet (e.g. running backend alone in dev). Be helpful.
    return JSONResponse(
        status_code=200,
        content={
            "app": settings.app_name,
            "message": "Backend is running. Build the frontend or use the Vite dev server.",
            "api_docs": "/docs",
            "health": "/api/health",
        },
    )
