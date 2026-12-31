"""FastAPI application entrypoint with OIDC-protected task and MCP endpoints."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from mcp.server.transport_security import TransportSecuritySettings
from starlette.routing import Route

from app.core.config import Settings, get_settings
from app.core.security import OidcProtectedASGIApp
from app.mcp_server import mcp
from app.routers.auth import router as auth_router
from app.routers.intranet import router as intranet_router
from app.routers.tasks import router as tasks_router
from app.services.adk_agent import configure_adk_env

logger = logging.getLogger(__name__)


def _build_mcp_starlette_app(settings: Settings) -> Any:
    allowed_hosts = settings.resolved_mcp_allowed_hosts
    if settings.is_local:
        for local_host in ("127.0.0.1:*", "localhost:*", "testserver"):
            if local_host not in allowed_hosts:
                allowed_hosts.append(local_host)

    transport_security = TransportSecuritySettings(
        enable_dns_rebinding_protection=bool(allowed_hosts),
        allowed_hosts=allowed_hosts,
    )
    return mcp.streamable_http_app(
        streamable_http_path="/mcp",
        stateless_http=True,
        host="0.0.0.0",
        transport_security=transport_security,
    )


@asynccontextmanager
async def lifespan(fastapi_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        configure_adk_env(settings)
    except RuntimeError:
        logger.warning(
            "Gemini/Vertex credentials not configured at startup; agent endpoints will fail closed."
        )

    fastapi_app.state.mcp_http_app = _build_mcp_starlette_app(settings)
    try:
        async with mcp.session_manager.run():
            yield
    finally:
        fastapi_app.state.mcp_http_app = None


app = FastAPI(
    title="Bank Employee Intranet API",
    version="0.5.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().allowed_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(intranet_router)
app.include_router(auth_router)
app.include_router(tasks_router)

# Mount the stateless Streamable HTTP MCP server at /mcp behind fail-closed OIDC JWT auth.
app.router.routes.append(
    Route(
        "/mcp",
        endpoint=OidcProtectedASGIApp(lambda: getattr(app.state, "mcp_http_app", None)),
        methods=["GET", "POST", "DELETE"],
        include_in_schema=False,
    )
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy"}
