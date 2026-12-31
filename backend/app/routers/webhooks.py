"""OIDC-authenticated Cloud Pub/Sub push webhook endpoints (event-driven automation)."""

from __future__ import annotations

import asyncio
import base64
import binascii
import json
import logging
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.core.dependencies import get_idempotency_store
from app.core.security import OidcPrincipal, require_oidc_principal
from app.models.schemas import (
    GmailWatchPayload,
    PubSubGmailWebhookResponse,
    PubSubPushEnvelope,
)
from app.routers.tasks import build_target_mcp_auth_headers
from app.services.adk_agent import run_briefing_pipeline
from app.services.idempotency import IdempotencyStore

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


def _decode_gmail_watch_payload(encoded_data: str) -> GmailWatchPayload:
    """Decode base64 Pub/Sub message data into a validated GmailWatchPayload."""
    try:
        raw_bytes = base64.b64decode(encoded_data, validate=True)
        decoded_obj = json.loads(raw_bytes.decode("utf-8"))
    except (binascii.Error, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pub/Sub message.data must be valid base64-encoded JSON.",
        ) from exc

    if not isinstance(decoded_obj, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Decoded Pub/Sub payload must be a JSON object.",
        )

    try:
        return GmailWatchPayload.model_validate(decoded_obj)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Decoded Gmail watch notification is missing required fields.",
        ) from exc


@router.post("/pubsub/gmail", response_model=PubSubGmailWebhookResponse)
async def handle_gmail_pubsub_push(
    envelope: PubSubPushEnvelope,
    principal: Annotated[OidcPrincipal, Depends(require_oidc_principal)],
    settings: Annotated[Settings, Depends(get_settings)],
    idempotency_store: Annotated[IdempotencyStore, Depends(get_idempotency_store)],
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> PubSubGmailWebhookResponse:
    """Process an OIDC-authenticated Gmail Pub/Sub push notification with idempotency."""
    expected_sub = settings.pubsub_expected_subscription.strip()
    if expected_sub and envelope.subscription != expected_sub:
        logger.warning(
            "Pub/Sub webhook rejected unexpected subscription=%s caller=%s",
            envelope.subscription,
            principal.email,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Pub/Sub subscription is not authorized for this webhook.",
        )

    watch_payload = _decode_gmail_watch_payload(envelope.message.data)
    idempotency_key = f"pubsub-gmail:{envelope.message.message_id}"

    claim = await asyncio.to_thread(
        idempotency_store.claim,
        idempotency_key,
        task_name="pubsub-gmail",
        caller_email=principal.email,
    )

    if claim.state == "already_processed" and claim.cached_response_json:
        logger.info(
            "Pub/Sub duplicate message ACKed idempotently: message_id=%s caller=%s",
            envelope.message.message_id,
            principal.email,
        )
        cached = PubSubGmailWebhookResponse.model_validate_json(claim.cached_response_json)
        return cached.model_copy(update={"status": "already_processed"})

    if claim.state == "in_progress":
        logger.warning(
            "Concurrent duplicate Pub/Sub push rejected: message_id=%s",
            envelope.message.message_id,
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Pub/Sub message is already being processed.",
        )

    prompt = (
        f"Otrzymano zdarzenie Gmail Watch (historyId={watch_payload.history_id}) "
        f"dla skrzynki {watch_payload.email_address}. "
        "Sprawdź najnowsze pilne wiadomości w Gmailu oraz dopasuj powiązane dane klienta i procedury "
        "w Bank CRM, przygotuj krótkie podsumowanie operacyjne. "
        "Nie twórz szkicu e-mail ani notatki CRM, chyba że treść jednoznacznie tego wymaga."
    )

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
            "Pub/Sub Gmail pipeline failed: message_id=%s history_id=%s error=%s",
            envelope.message.message_id,
            watch_payload.history_id,
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Event-driven Gmail agent execution failed.",
        ) from exc

    response = PubSubGmailWebhookResponse(
        status="processed",
        message_id=envelope.message.message_id,
        history_id=watch_payload.history_id,
        email_address=watch_payload.email_address,
        caller_email=principal.email,
        processed_at=datetime.now(UTC),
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
        "Pub/Sub Gmail event processed: message_id=%s history_id=%s tools_count=%d",
        response.message_id,
        response.history_id,
        len(response.tools_called),
    )
    return response
