from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.core.dependencies import get_gemini_service
from app.main import app
from app.services.gemini_service import GeminiService


@pytest.fixture
def client() -> Iterator[TestClient]:
    """TestClient with Gemini overridden to offline mode via FastAPI DI."""
    app.dependency_overrides[get_gemini_service] = lambda: GeminiService(
        client=None,
        model="test-model",
    )
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
