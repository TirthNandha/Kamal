"""Google OAuth 2.0 authorization-code flow + encrypted token storage.

We request the minimum scopes Kamal needs (sign-in + Gmail/Calendar/Tasks/Drive).
Refresh tokens are encrypted at rest with Fernet (``TOKEN_ENCRYPTION_KEY``) and
stored via the state store. Built for the "test users" model: no Google app
verification is required for the user + judges added as test users.

Google technologies: Google OAuth 2.0, Google Identity (userinfo).
"""

from __future__ import annotations

import json
import os
from typing import Any

from app.config import settings
from app.logging_config import get_logger

log = get_logger("google.oauth")

# Minimum necessary scopes. gmail.readonly/send + calendar are "sensitive/restricted";
# fine for test users. drive.file limits Drive access to files this app creates.
SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/tasks",
    "https://www.googleapis.com/auth/drive.file",
]

# Relax oauthlib so a returned scope superset (Google always adds 'openid') is OK,
# and allow the http://localhost redirect during local dev.
os.environ.setdefault("OAUTHLIB_RELAX_TOKEN_SCOPE", "1")
if settings.oauth_redirect_uri.startswith("http://"):
    os.environ.setdefault("OAUTHLIB_INSECURE_TRANSPORT", "1")


def oauth_configured() -> bool:
    """True if the OAuth client id + secret are set."""
    return settings.oauth_configured


# --------------------------------------------------------------------------- #
# Token encryption (Fernet)
# --------------------------------------------------------------------------- #
def _fernet():
    key = settings.token_encryption_key
    if not key:
        return None
    from cryptography.fernet import Fernet

    return Fernet(key.encode())


def _encrypt(plaintext: str) -> str:
    f = _fernet()
    return f.encrypt(plaintext.encode()).decode() if f else plaintext


def _decrypt(ciphertext: str) -> str:
    f = _fernet()
    return f.decrypt(ciphertext.encode()).decode() if f else ciphertext


# --------------------------------------------------------------------------- #
# Flow
# --------------------------------------------------------------------------- #
def _client_config() -> dict:
    return {
        "web": {
            "client_id": settings.google_oauth_client_id,
            "client_secret": settings.google_oauth_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [settings.oauth_redirect_uri],
        }
    }


def _build_flow(state: str | None = None):
    from google_auth_oauthlib.flow import Flow

    flow = Flow.from_client_config(_client_config(), scopes=SCOPES, state=state)
    flow.redirect_uri = settings.oauth_redirect_uri
    return flow


def authorization_url() -> tuple[str, str]:
    """Return (authorization_url, state) to redirect the user to Google.

    ``access_type=offline`` + ``prompt=consent`` ensures we receive a refresh token.
    """
    flow = _build_flow()
    url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    return url, state


def exchange_code(code: str, state: str | None = None):
    """Exchange an authorization code for credentials (after the callback)."""
    flow = _build_flow(state=state)
    flow.fetch_token(code=code)
    return flow.credentials


def fetch_userinfo(credentials) -> dict[str, Any]:
    """Fetch the signed-in user's email/name/id from the Google userinfo endpoint."""
    from googleapiclient.discovery import build

    service = build("oauth2", "v2", credentials=credentials, cache_discovery=False)
    return service.userinfo().get().execute()


# --------------------------------------------------------------------------- #
# Credential (de)serialization + persistence
# --------------------------------------------------------------------------- #
def _credentials_to_json(credentials) -> str:
    data = {
        "token": credentials.token,
        "refresh_token": credentials.refresh_token,
        "token_uri": credentials.token_uri,
        "client_id": credentials.client_id,
        "client_secret": credentials.client_secret,
        "scopes": list(credentials.scopes or SCOPES),
        "expiry": credentials.expiry.isoformat() if credentials.expiry else None,
    }
    return json.dumps(data)


def _credentials_from_json(raw: str):
    from datetime import datetime

    from google.oauth2.credentials import Credentials

    data = json.loads(raw)
    expiry = data.pop("expiry", None)
    creds = Credentials(
        token=data.get("token"),
        refresh_token=data.get("refresh_token"),
        token_uri=data.get("token_uri"),
        client_id=data.get("client_id"),
        client_secret=data.get("client_secret"),
        scopes=data.get("scopes"),
    )
    if expiry:
        # Credentials.expiry is naive UTC.
        creds.expiry = datetime.fromisoformat(expiry).replace(tzinfo=None)
    return creds


def store_credentials(user_id: str, credentials) -> None:
    """Encrypt and persist a user's credentials."""
    from app.store import get_store

    blob = _encrypt(_credentials_to_json(credentials))
    get_store().save_credentials(user_id, blob)
    log.info("Stored OAuth credentials for user %s", user_id)


def load_credentials(user_id: str):
    """Load a user's credentials, refreshing the access token if expired.

    Returns a ``google.oauth2.credentials.Credentials`` or None if not connected.
    """
    from app.store import get_store

    blob = get_store().get_credentials(user_id)
    if not blob:
        return None
    creds = _credentials_from_json(_decrypt(blob))

    if creds.expired and creds.refresh_token:
        from google.auth.transport.requests import Request

        creds.refresh(Request())
        store_credentials(user_id, creds)  # persist the refreshed token
        log.info("Refreshed OAuth token for user %s", user_id)
    return creds
