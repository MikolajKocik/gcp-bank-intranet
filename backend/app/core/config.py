"""Application settings loaded from environment variables and local .env."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    app_env: str = "production"
    log_level: str = "INFO"

    gemini_api_key: str = ""
    use_vertex_ai: bool = False
    gcp_project_id: str = ""
    gcp_location: str = "europe-central2"
    gemini_model: str = "gemini-3.5-flash-lite"

    google_oauth_client_id: str = ""
    google_oauth_client_secret: str = ""
    google_oauth_redirect_uri: str = "http://localhost:8000/auth/callback"
    google_token_path: str = "token.json"
    google_oauth_token_json: str = ""

    mcp_server_url: str = ""
    crm_mcp_server_url: str = ""
    mcp_allowed_hosts: str = ""
    oidc_audience: str = ""
    oidc_allowed_emails: str = ""
    pubsub_gmail_topic: str = ""
    pubsub_expected_subscription: str = ""
    idempotency_db_path: str = "/tmp/bank_intranet_idempotency.db"
    crm_db_path: str = "/tmp/bank_intranet_crm.db"
    cors_allowed_origins: str = "http://localhost:5173,http://localhost:8080"

    model_config = SettingsConfigDict(env_file=_ROOT_ENV, extra="ignore")

    @property
    def is_local(self) -> bool:
        return self.app_env.strip().lower() == "local"

    @property
    def allowed_oidc_emails(self) -> frozenset[str]:
        return frozenset(
            email.strip().lower()
            for email in self.oidc_allowed_emails.split(",")
            if email.strip()
        )

    @property
    def allowed_cors_origins(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_allowed_origins.split(",")
            if origin.strip()
        ]

    @property
    def resolved_mcp_allowed_hosts(self) -> list[str]:
        hosts = [
            host.strip()
            for host in self.mcp_allowed_hosts.split(",")
            if host.strip()
        ]
        if self.oidc_audience:
            parsed_aud = urlparse(self.oidc_audience)
            if parsed_aud.netloc and parsed_aud.netloc not in hosts:
                hosts.append(parsed_aud.netloc)
        if self.mcp_server_url:
            parsed_mcp = urlparse(self.mcp_server_url)
            if parsed_mcp.netloc and parsed_mcp.netloc not in hosts:
                hosts.append(parsed_mcp.netloc)
        if self.crm_mcp_server_url:
            parsed_crm = urlparse(self.crm_mcp_server_url)
            if parsed_crm.netloc and parsed_crm.netloc not in hosts:
                hosts.append(parsed_crm.netloc)
        return hosts


@lru_cache
def get_settings() -> Settings:
    return Settings()