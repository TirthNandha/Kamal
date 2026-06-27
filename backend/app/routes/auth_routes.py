"""Authentication routes — Google OAuth sign-in (test-user model).

Flow:
  /api/auth/login    -> redirect the browser to Google's consent screen
  /api/auth/callback -> exchange the code, create/login the user, store tokens
  /api/auth/logout   -> clear the session
  /api/auth/me       -> current session user + Google connection status

The session user id is kept in a signed cookie (Starlette SessionMiddleware).
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.config import settings
from app.google import oauth
from app.google.services import is_connected
from app.logging_config import get_logger
from app.models import User
from app.store import get_store

log = get_logger("routes.auth")
router = APIRouter(prefix="/auth", tags=["auth"])


def _post_login_redirect() -> str:
    """Where to send the browser after a successful login."""
    return "/" if settings.is_production else settings.frontend_origin


def current_user(request: Request) -> User | None:
    """Resolve the logged-in user from the session, if any."""
    user_id = request.session.get("user_id")
    return get_store().get_user(user_id) if user_id else None


@router.get("/login")
def login(request: Request):
    """Begin the OAuth flow by redirecting to Google."""
    if not oauth.oauth_configured():
        raise HTTPException(
            status_code=503,
            detail="Google OAuth is not configured. Set GOOGLE_OAUTH_CLIENT_ID/SECRET.",
        )
    url, state = oauth.authorization_url()
    request.session["oauth_state"] = state
    return RedirectResponse(url)


@router.get("/callback")
def callback(request: Request, code: str | None = None, state: str | None = None, error: str | None = None):
    """Handle Google's redirect: exchange the code and sign the user in."""
    if error:
        log.warning("OAuth error from Google: %s", error)
        return RedirectResponse(f"{_post_login_redirect()}?auth_error={error}")
    if not code:
        raise HTTPException(status_code=400, detail="Missing authorization code")

    expected_state = request.session.get("oauth_state")
    if expected_state and state and state != expected_state:
        raise HTTPException(status_code=400, detail="OAuth state mismatch")

    credentials = oauth.exchange_code(code, state=state)
    info = oauth.fetch_userinfo(credentials)
    email = info.get("email", "")
    name = info.get("name", email.split("@")[0] if email else "User")

    store = get_store()
    user = store.get_user_by_email(email) or store.save_user(User(email=email, name=name))
    oauth.store_credentials(user.id, credentials)

    request.session["user_id"] = user.id
    request.session.pop("oauth_state", None)
    log.info("User signed in: %s (%s)", email, user.id)
    return RedirectResponse(_post_login_redirect())


@router.post("/logout")
def logout(request: Request) -> dict:
    """Clear the session (does not revoke Google tokens)."""
    request.session.clear()
    return {"ok": True}


@router.get("/me")
def me(request: Request) -> dict:
    """Return the current session user and Google connection status."""
    user = current_user(request)
    if not user:
        return {"authenticated": False, "user": None, "google_connected": False}
    return {
        "authenticated": True,
        "user": {
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "timezone": user.timezone,
            "work_start_hour": user.work_start_hour,
            "work_end_hour": user.work_end_hour,
        },
        "google_connected": is_connected(user.id),
        "oauth_configured": oauth.oauth_configured(),
    }
