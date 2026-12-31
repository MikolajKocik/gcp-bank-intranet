"""OIDC-authenticated background task endpoints triggered by Cloud Scheduler or Pub/Sub."""

from __future__ import annotations

import asyncio
import logging
import re
from datetime import UTC, datetime
from typing import Annotated
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.core.config import Settings, get_settings
from app.core.dependencies import get_idempotency_store
from app.core.security import (
    OidcPrincipal,
    extract_bearer_token,
    fetch_service_oidc_token,
    require_oidc_principal,
)
from app.models.schemas import DailyBriefingTaskRequest, DailyBriefingTaskResponse
from app.services.adk_agent import DEFAULT_BRIEFING_PROMPT, run_briefing_pipeline
from app.services.idempotency import IdempotencyStore

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tasks", tags=["tasks"])

_IDEMPOTENCY_KEY_RE = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")


def _resolve_idempotency_key(
    header_key: str | None,
    payload: DailyBriefingTaskRequest,
) -> str:
    raw_key = header_key or payload.idempotency_key
    if raw_key is not None:
        cleaned = raw_key.strip()
        if not _IDEMPOTENCY_KEY_RE.fullmatch(cleaned):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid idempotency key format.",
            )
        return cleaned

    target_date = payload.run_date or datetime.now(UTC).date()
    return f"daily-briefing:{target_date.isoformat()}"


async def build_target_mcp_auth_headers(
    *,
    target_url: str,
    settings: Settings,
    incoming_authorization: str | None,
) -> dict[str, str]:
    """Build Bearer auth headers for a downstream MCP server (fail-closed outside local).

    - When calling a co-hosted MCP mount (same host as `oidc_audience`), reuses the
      already-verified incoming OIDC Bearer token.
    - When calling a separate Cloud Run MCP service, mints a fresh OIDC ID token via
      Google Cloud ADC/Metadata server scoped to the target MCP service origin.
    """
    cleaned_url = target_url.strip()
    if not cleaned_url:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Target MCP server URL is not configured.",
        )

    parsed_mcp = urlparse(cleaned_url)
    parsed_aud = urlparse(settings.oidc_audience.strip())

    if parsed_mcp.netloc and parsed_aud.netloc and parsed_mcp.netloc == parsed_aud.netloc:
        token = extract_bearer_token(incoming_authorization)
        return {"Authorization": f"Bearer {token}"}

    if not settings.is_local:
        target_audience = f"{parsed_mcp.scheme}://{parsed_mcp.netloc}"
        try:
            service_token = await asyncio.to_thread(fetch_service_oidc_token, target_audience)
        except Exception as exc:
            logger.error(
                "Failed to mint service-to-service OIDC token for MCP audience=%s: %s",
                target_audience,
                type(exc).__name__,
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to obtain OIDC credentials for downstream MCP service.",
            ) from exc
        return {"Authorization": f"Bearer {service_token}"}

    token = extract_bearer_token(incoming_authorization)
    return {"Authorization": f"Bearer {token}"}


@router.post("/daily-briefing", response_model=DailyBriefingTaskResponse)
async def trigger_daily_briefing(
    principal: Annotated[OidcPrincipal, Depends(require_oidc_principal)],
    settings: Annotated[Settings, Depends(get_settings)],
    idempotency_store: Annotated[IdempotencyStore, Depends(get_idempotency_store)],
    payload: DailyBriefingTaskRequest | None = None,
    x_idempotency_key: Annotated[str | None, Header(alias="X-Idempotency-Key")] = None,
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> DailyBriefingTaskResponse:
    """Execute the daily ADK briefing pipeline with OIDC auth and atomic idempotency."""
    request_data = payload or DailyBriefingTaskRequest()
    idempotency_key = _resolve_idempotency_key(x_idempotency_key, request_data)

    claim = await asyncio.to_thread(
        idempotency_store.claim,
        idempotency_key,
        task_name="daily-briefing",
        caller_email=principal.email,
    )

    if claim.state == "already_processed" and claim.cached_response_json:
        logger.info(
            "Idempotent replay detected: key=%s caller=%s",
            idempotency_key,
            principal.email,
        )
        cached = DailyBriefingTaskResponse.model_validate_json(claim.cached_response_json)
        return cached.model_copy(update={"status": "already_processed"})

    if claim.state == "in_progress":
        logger.warning(
            "Concurrent duplicate task rejected: key=%s caller=%s",
            idempotency_key,
            principal.email,
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Task execution is already in progress for this idempotency key.",
        )

    prompt = request_data.prompt or DEFAULT_BRIEFING_PROMPT
    try:
        mcp_headers = await build_target_mcp_auth_headers(
            target_url=settings.mcp_server_url,
            settings=settings,
            incoming_authorization=authorization,
        )
        crm_url = settings.crm_mcp_server_url.strip() or None
        crm_headers: dict[str, str] | None = None
        if crm_url:
            crm_headers = await build_target_mcp_auth_headers(
                target_url=crm_url,
                settings=settings,
                incoming_authorization=authorization,
            )

        result = await run_briefing_pipeline(
            prompt,
            user_id=principal.email,
            mcp_url=settings.mcp_server_url,
            headers=mcp_headers,
            crm_mcp_url=crm_url,
            crm_headers=crm_headers,
            settings=settings,
        )
    except HTTPException:
        await asyncio.to_thread(idempotency_store.mark_failed, idempotency_key)
        raise
    except Exception as exc:
        await asyncio.to_thread(idempotency_store.mark_failed, idempotency_key)
        logger.error(
            "Daily briefing pipeline failed: key=%s caller=%s error=%s",
            idempotency_key,
            principal.email,
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Daily briefing agent execution failed.",
        ) from exc

    response = DailyBriefingTaskResponse(
        status="completed",
        idempotency_key=idempotency_key,
        executed_at=datetime.now(UTC),
        caller_email=principal.email,
        briefing=result.briefing,
        action_summary=result.action_summary,
        tools_called=result.tools_called,
    )
    await asyncio.to_thread(
        idempotency_store.mark_completed,
        idempotency_key,
        response.model_dump_json(),
    )
    logger.info(
        "Daily briefing completed: key=%s caller=%s tools_count=%d",
        idempotency_key,
        principal.email,
        len(response.tools_called),
    )
    return response
