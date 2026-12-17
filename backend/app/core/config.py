"""Application settings loaded from environment variables and local .env."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    gemini_api_key: str = ""
    use_vertex_ai: bool = False
    gcp_project_id: str = ""
    gcp_location: str = "europe-central2"
    gemini_model: str = "gemini-3.5-flash-lite"
    google_oauth_client_id: str = ""
    google_oauth_client_secret: str = ""
    google_oauth_redirect_uri: str = "http://localhost:8000/auth/callback"
    google_token_path: str = "token.json"

    model_config = SettingsConfigDict(env_file=_ROOT_ENV, extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()