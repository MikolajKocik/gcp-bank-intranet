"""Gemini AI client wrapper for generating document summaries."""

from __future__ import annotations

import logging

from google import genai
from google.genai import types
from google.genai.errors import APIError

from app.utils.agent_utils import Prompts, load_prompt_from_yaml

logger = logging.getLogger(__name__)


class GeminiService:
    def __init__(self, client: genai.Client | None, model: str) -> None:
        self._client = client
        self._model = model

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

        try:
            response = self._client.models.generate_content(
                model=self._model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=template.system_instruction,
                    temperature=template.temperature,
                ),
            )
        except (APIError, OSError, ValueError) as exc:
            logger.warning(
                "Gemini summary failed (%s v%s): %s",
                template.name,
                template.version,
                exc,
            )
            return ""

        return (response.text or "").strip()
