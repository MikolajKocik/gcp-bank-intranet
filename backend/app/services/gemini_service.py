"""Gemini AI client wrapper for document summaries and structured email triage."""

from __future__ import annotations

import logging

from google import genai
from google.genai import types
from google.genai.errors import APIError
from pydantic import ValidationError

from app.models.schemas import EmailAnalysis
from app.utils.agent_utils import Prompts, load_prompt_from_yaml
from app.utils.decorators import gemini_retry

logger = logging.getLogger(__name__)


class GeminiService:
    def __init__(self, client: genai.Client | None, model: str) -> None:
        self._client = client
        self._model = model

    @gemini_retry
    def _generate_text(self, contents: str, config: types.GenerateContentConfig) -> str:
        """Call Gemini with exponential backoff retry on transient errors."""
        if self._client is None:
            return ""
        response = self._client.models.generate_content(
            model=self._model,
            contents=contents,
            config=config,
        )
        return (response.text or "").strip()

    def summarize_document(
        self,
        filename: str,
        file_type: str,
        columns: list[str],
        preview_rows: list[dict[str, str | int | float]],
        anomalies: list[str],
    ) -> str:
        if self._client is None:
            return ""

        template = load_prompt_from_yaml(Prompts.SUMMARIZE_DOCUMENT)
        user_prompt = template.render(
            filename=filename,
            file_type=file_type,
            columns=", ".join(columns),
            anomalies=", ".join(anomalies) or "brak",
            preview=preview_rows[:10],
        )
        config = types.GenerateContentConfig(
            system_instruction=template.system_instruction,
            temperature=template.temperature,
        )

        try:
            return self._generate_text(contents=user_prompt, config=config)
        except (APIError, OSError, ValueError) as exc:
            logger.warning(
                "Gemini summary failed (%s v%s): %s",
                template.name,
                template.version,
                exc,
            )
            return ""

    def analyze_email(
        self,
        sender: str,
        subject: str,
        snippet: str,
    ) -> EmailAnalysis | None:
        """Classify an email and extract tasks using Gemini Structured Outputs."""
        if self._client is None:
            return None

        template = load_prompt_from_yaml(Prompts.GMAIL_TRIAGE)
        user_prompt = template.render(
            sender=sender,
            subject=subject,
            snippet=snippet,
        )
        config = types.GenerateContentConfig(
            system_instruction=template.system_instruction,
            temperature=template.temperature,
            response_mime_type="application/json",
            response_schema=EmailAnalysis,
        )

        try:
            raw_json = self._generate_text(contents=user_prompt, config=config)
            if not raw_json:
                return None
            return EmailAnalysis.model_validate_json(raw_json)
        except (APIError, OSError, ValueError, ValidationError) as exc:
            logger.warning(
                "Gemini email triage failed (%s v%s): %s",
                template.name,
                template.version,
                exc,
            )
            return None
