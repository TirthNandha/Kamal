"""Request-time helpers shared by routes.

``resolve_user`` returns the logged-in session user, or falls back to a stable
persistent **demo user** so the entire app (and the killer demo) is usable with
no login at all — important for judging.
"""

from __future__ import annotations

from fastapi import Request

from app.demo.seed_data import DEMO_USER_ID, get_demo_user
from app.models import User
from app.store import get_store


def resolve_user(request: Request) -> User:
    """Return the current user: the session user if logged in, else the demo user."""
    store = get_store()
    user_id = request.session.get("user_id")
    if user_id:
        user = store.get_user(user_id)
        if user:
            return user
    return store.get_user(DEMO_USER_ID) or store.save_user(get_demo_user())
