"""Fail-closed Google OIDC JWT authentication for Cloud Scheduler, Pub/Sub, and MCP endpoints."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Callable
from typing import Annotated, Any

from fastapi import Depends, Header, HTTPException, status
from google.auth.exceptions import GoogleAuthError
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from pydantic import BaseModel, Field

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

ALLOWED_GOOGLE_ISSUERS = frozenset({"https://accounts.google.com", "accounts.google.com"})


class OidcPrincipal(BaseModel):
    """Verified identity extracted from a Google-signed OIDC ID token."""

    sub: str = Field(min_length=1)
    email: str = Field(min_length=3)
    email_verified: bool
    issuer: str = Field(min_length=1)
    audience: str = Field(min_length=1)


def extract_bearer_token(authorization: str | None) -> str:
    """Extract a Bearer JWT from an Authorization header (fail-closed)."""
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    parts = authorization.strip().split(" ")
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header must use Bearer scheme.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return parts[1].strip()


def verify_oidc_token(token: str, settings: Settings) -> OidcPrincipal:
    """Verify a Google-signed OIDC ID token against expected audience and caller allowlist.

    Enforces fail-closed defaults:
    - OIDC_AUDIENCE and OIDC_ALLOWED_EMAILS must both be configured.
    - Issuer must be Google Accounts.
    - email_verified must be True and caller email must match OIDC_ALLOWED_EMAILS.
    """
    audience = settings.oidc_audience.strip()
    if not audience:
        logger.error("OIDC verification failed closed: OIDC_AUDIENCE is not configured.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OIDC authentication is not configured.",
        )

    allowed_emails = settings.allowed_oidc_emails
    if not allowed_emails:
        logger.error("OIDC verification failed closed: OIDC_ALLOWED_EMAILS is not configured.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OIDC caller allowlist is not configured.",
        )

    try:
        claims: dict[str, Any] = google_id_token.verify_oauth2_token(
            token,
            google_requests.Request(),
            audience=audience,
        )
    except (ValueError, GoogleAuthError) as exc:
        logger.warning("OIDC token verification rejected: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired OIDC token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    issuer = str(claims.get("iss", ""))
    sub = str(claims.get("sub", ""))
    email = str(claims.get("email", "")).strip().lower()
    email_verified = claims.get("email_verified") is True

    if issuer not in ALLOWED_GOOGLE_ISSUERS or not sub or not email or not email_verified:
        logger.warning(
            "OIDC claims validation failed: iss=%s email_verified=%s",
            issuer,
            email_verified,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="OIDC token claims are incomplete or unverified.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if email not in allowed_emails:
        logger.warning("OIDC authorization denied for caller=%s", email)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Caller identity is not authorized for this endpoint.",
        )

    logger.info("OIDC authentication succeeded: caller=%s sub=%s", email, sub)
    return OidcPrincipal(
        sub=sub,
        email=email,
        email_verified=email_verified,
        issuer=issuer,
        audience=audience,
    )


async def require_oidc_principal(
    settings: Annotated[Settings, Depends(get_settings)],
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> OidcPrincipal:
    """FastAPI dependency enforcing Google OIDC Bearer JWT verification."""
    token = extract_bearer_token(authorization)
    return await asyncio.to_thread(verify_oidc_token, token, settings)


def fetch_service_oidc_token(target_audience: str) -> str:
    """Mint a Google-signed OIDC ID token via ADC/Metadata server for Cloud Run S2S auth."""
    if not target_audience.strip():
        raise ValueError("target_audience must be a non-empty URL.")
    return str(google_id_token.fetch_id_token(google_requests.Request(), target_audience.strip()))


class OidcProtectedASGIApp:
    """ASGI middleware enforcing fail-closed OIDC Bearer JWT verification on mounted apps."""

    def __init__(self, app_getter: Callable[[], Any]) -> None:
        self._app_getter = app_getter

    def _resolve_app(self) -> Any:
        target = self._app_getter()
        if target is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Protected downstream ASGI app is not initialized.",
            )
        return target

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") != "http":
            target = self._resolve_app()
            await target(scope, receive, send)
            return

        auth_header: str | None = None
        for key, value in scope.get("headers", []):
            if key.lower() == b"authorization":
                auth_header = value.decode("latin-1")
                break

        settings = get_settings()
        try:
            token = extract_bearer_token(auth_header)
            principal = await asyncio.to_thread(verify_oidc_token, token, settings)
            target = self._resolve_app()
        except HTTPException as exc:
            body = json.dumps({"detail": exc.detail}).encode("utf-8")
            response_headers: list[tuple[bytes, bytes]] = [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode("ascii")),
            ]
            if exc.headers:
                for header_key, header_val in exc.headers.items():
                    response_headers.append(
                        (header_key.lower().encode("latin-1"), header_val.encode("latin-1"))
                    )
            await send(
                {
                    "type": "http.response.start",
                    "status": exc.status_code,
                    "headers": response_headers,
                }
            )
            await send({"type": "http.response.body", "body": body})
            return

        scope.setdefault("state", {})["oidc_principal"] = principal
        await target(scope, receive, send)
