"""FastAPI application entrypoint with OIDC-protected task and multi-MCP endpoints."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from starlette.routing import Route

from app.core.config import Settings, get_settings
from app.core.security import OidcProtectedASGIApp
from app.crm_mcp_server import crm_mcp
from app.mcp_server import mcp
from app.routers.auth import router as auth_router
from app.routers.intranet import router as intranet_router
from app.routers.tasks import router as tasks_router
from app.routers.webhooks import router as webhooks_router
from app.services.adk_agent import configure_adk_env

logger = logging.getLogger(__name__)


def _build_mcp_starlette_app(server: MCPServer, path: str, settings: Settings) -> Any:
    allowed_hosts = settings.resolved_mcp_allowed_hosts
    if settings.is_local:
        for local_host in ("127.0.0.1:*", "localhost:*", "testserver"):
            if local_host not in allowed_hosts:
                allowed_hosts.append(local_host)

    transport_security = TransportSecuritySettings(
        enable_dns_rebinding_protection=bool(allowed_hosts),
        allowed_hosts=allowed_hosts,
    )
    return server.streamable_http_app(
        streamable_http_path=path,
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

    fastapi_app.state.mcp_http_app = _build_mcp_starlette_app(mcp, "/mcp", settings)
    fastapi_app.state.crm_mcp_http_app = _build_mcp_starlette_app(crm_mcp, "/mcp-crm", settings)

    try:
        async with AsyncExitStack() as stack:
            await stack.enter_async_context(mcp.session_manager.run())
            await stack.enter_async_context(crm_mcp.session_manager.run())
            yield
    finally:
        fastapi_app.state.mcp_http_app = None
        fastapi_app.state.crm_mcp_http_app = None


app = FastAPI(
    title="Bank Employee Intranet API",
    version="0.8.0",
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
app.include_router(webhooks_router)

# Mount both stateless Streamable HTTP MCP servers behind fail-closed OIDC JWT auth.
app.router.routes.append(
    Route(
        "/mcp",
        endpoint=OidcProtectedASGIApp(lambda: getattr(app.state, "mcp_http_app", None)),
        methods=["GET", "POST", "DELETE"],
        include_in_schema=False,
    )
)
app.router.routes.append(
    Route(
        "/mcp-crm",
        endpoint=OidcProtectedASGIApp(lambda: getattr(app.state, "crm_mcp_http_app", None)),
        methods=["GET", "POST", "DELETE"],
        include_in_schema=False,
    )
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy"}
