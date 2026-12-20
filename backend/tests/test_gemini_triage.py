from unittest.mock import MagicMock

from google.genai.errors import APIError

from app.core.config import Settings
from app.models.schemas import EmailAnalysis, EmailItem
from app.services.gemini_service import GeminiService
from app.services.gmail_service import _EMAIL_ANALYSIS_CACHE, GmailService
from app.utils.decorators import is_retryable_gemini_error


def test_is_retryable_gemini_error() -> None:
    assert is_retryable_gemini_error(OSError("network reset")) is True
    assert is_retryable_gemini_error(APIError(429, {})) is True
    assert is_retryable_gemini_error(APIError(503, {})) is True
    assert is_retryable_gemini_error(APIError(400, {})) is False
    assert is_retryable_gemini_error(APIError(404, {})) is False
    assert is_retryable_gemini_error(ValueError("bad input")) is False


def test_gmail_enriches_and_caches_ai_analysis() -> None:
    _EMAIL_ANALYSIS_CACHE.clear()
    fake_gemini = MagicMock(spec=GeminiService)
    fake_gemini.analyze_email.return_value = EmailAnalysis(
        priority="urgent",
        category="Compliance",
        ai_summary="Pilna prośba o przegląd raportu AML do piątku.",
        requires_action=True,
        tasks=["Zweryfikować raport AML"],
    )

    service = GmailService(settings=Settings(), gemini_service=fake_gemini)
    raw_item = EmailItem(
        id="msg-cache-test-1",
        sender="Compliance Team",
        sender_email="compliance@bank.pl",
        subject="Pilne: Raport AML",
        received_at="19.12.2026 10:00",
        priority="info",
        category="Ogólne",
        snippet="Proszę o pilny przegląd raportu AML do piątku.",
        ai_summary="",
        requires_action=False,
        extracted_tasks=[],
    )

    enriched_first = service._enrich_with_ai(raw_item)
    enriched_second = service._enrich_with_ai(raw_item)

    assert enriched_first.priority == "urgent"
    assert enriched_first.category == "Compliance"
    assert enriched_first.requires_action is True
    assert len(enriched_first.extracted_tasks) == 1
    assert enriched_first.extracted_tasks[0].title == "Zweryfikować raport AML"
    assert enriched_second == enriched_first
    assert fake_gemini.analyze_email.call_count == 1

