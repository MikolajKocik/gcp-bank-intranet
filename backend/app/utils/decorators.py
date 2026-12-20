"""Reusable retry decorators for resilient external API calls."""

from __future__ import annotations

from google.genai.errors import APIError
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential_jitter,
)

RETRYABLE_HTTP_CODES = frozenset({429, 500, 502, 503, 504})


def is_retryable_gemini_error(exc: BaseException) -> bool:
    """Retry only on transient network errors or rate-limit/5xx responses."""
    if isinstance(exc, OSError):
        return True
    if isinstance(exc, APIError):
        return exc.code in RETRYABLE_HTTP_CODES
    return False


gemini_retry = retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential_jitter(initial=1, max=8),
    retry=retry_if_exception(is_retryable_gemini_error),
    reraise=True,
)