"""Google OAuth 2.0 helper utilities (with PKCE, CSRF state check, and Secret Manager support)."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow

from app.core.config import Settings

logger = logging.getLogger(__name__)

GMAIL_COMPOSE_SCOPE = "https://www.googleapis.com/auth/gmail.compose"

GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/calendar.readonly",
    "https://www.googleapis.com/auth/drive.readonly",
    "https://www.googleapis.com/auth/gmail.messages.readonly",
    GMAIL_COMPOSE_SCOPE,
]

# In-memory map of OAuth `state` -> PKCE `code_verifier` for active login flows.
_PENDING_VERIFIERS: dict[str, str] = {}


def _build_flow(settings: Settings, *, code_verifier: str | None = None) -> Flow:
    if not settings.google_oauth_client_id or not settings.google_oauth_client_secret:
        raise ValueError("Google OAuth credentials are not configured.")

    client_config = {
        "web": {
            "client_id": settings.google_oauth_client_id,
            "client_secret": settings.google_oauth_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    }

    return Flow.from_client_config(
        client_config,
        scopes=GOOGLE_SCOPES,
        redirect_uri=settings.google_oauth_redirect_uri,
        code_verifier=code_verifier,
        autogenerate_code_verifier=code_verifier is None,
    )


def get_auth_url(settings: Settings) -> str:
    flow = _build_flow(settings)
    auth_url, state = flow.authorization_url(
        access_type="offline",
        prompt="consent",
        include_granted_scopes="true",
    )
    if flow.code_verifier:
        _PENDING_VERIFIERS[str(state)] = str(flow.code_verifier)
    return str(auth_url)


def exchange_code_for_token(code: str, state: str, settings: Settings) -> None:
    code_verifier = _PENDING_VERIFIERS.pop(state, None)
    if not code_verifier:
        raise ValueError("Invalid or expired OAuth state. Restart login at /auth/login.")

    flow = _build_flow(settings, code_verifier=code_verifier)
    flow.fetch_token(code=code)
    token_path = Path(settings.google_token_path)
    token_path.write_text(flow.credentials.to_json(), encoding="utf-8")


def load_credentials(settings: Settings) -> Credentials | None:
    """Load Google OAuth credentials from Secret Manager JSON env or token file mount.

    Handles read-only Cloud Run Secret Manager volume mounts gracefully on refresh.
    """
    creds: Credentials | None = None
    token_path: Path | None = None

    if settings.google_oauth_token_json.strip():
        try:
            token_info = json.loads(settings.google_oauth_token_json)
        except json.JSONDecodeError:
            logger.error("GOOGLE_OAUTH_TOKEN_JSON is not valid JSON.")
            return None
        if not isinstance(token_info, dict):
            logger.error("GOOGLE_OAUTH_TOKEN_JSON must decode to a JSON object.")
            return None
        creds = Credentials.from_authorized_user_info(token_info, GOOGLE_SCOPES)
    else:
        token_path = Path(settings.google_token_path)
        if not token_path.is_file():
            return None
        creds = Credentials.from_authorized_user_file(str(token_path), GOOGLE_SCOPES)

    if creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError:
            logger.warning("Stored Google OAuth token could not be refreshed; re-login required.")
            return None
        if token_path is not None:
            try:
                token_path.write_text(creds.to_json(), encoding="utf-8")
            except OSError:
                # Secret Manager volume mounts on Cloud Run are read-only by design.
                logger.info(
                    "Refreshed Google OAuth token in memory (token mount is read-only)."
                )

    return creds if creds.valid else None
