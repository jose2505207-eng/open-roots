"""Open Roots core API application factory.

Run locally:   uvicorn --factory openroots_api.main:create_app --reload
In containers: see infrastructure/docker/api.Dockerfile
"""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable

import structlog
from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from openroots_api import CORE_API_VERSION, __version__
from openroots_api.api import build_api_router
from openroots_api.config import Settings, get_settings
from openroots_api.logging import configure_logging, get_logger

REQUEST_ID_HEADER = "X-Request-ID"


def _error_body(code: str, message: str, request_id: str | None) -> dict[str, object]:
    """Single structured error shape for every API error response."""
    return {"error": {"code": code, "message": message, "request_id": request_id}}


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    log = get_logger("openroots.api")

    app = FastAPI(
        title="Open Roots",
        version=__version__,
        description="Core platform API for the Open Roots regenerative-agriculture platform.",
        docs_url="/docs",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*", REQUEST_ID_HEADER],
    )

    @app.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request_id = request.headers.get(REQUEST_ID_HEADER) or str(uuid.uuid4())
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers[REQUEST_ID_HEADER] = request_id
        return response

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_body(
                code=f"http_{exc.status_code}",
                message=str(exc.detail),
                request_id=getattr(request.state, "request_id", None),
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=_error_body(
                code="validation_error",
                message=str(exc.errors()),
                request_id=getattr(request.state, "request_id", None),
            ),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        # Log the full exception; return a safe body that leaks no internals.
        log.exception("unhandled_error", path=request.url.path)
        return JSONResponse(
            status_code=500,
            content=_error_body(
                code="internal_error",
                message="An internal error occurred.",
                request_id=getattr(request.state, "request_id", None),
            ),
        )

    @app.get("/health", tags=["platform"])
    async def health() -> dict[str, str]:
        """Liveness: the process is up. No dependency checks."""
        return {"status": "ok", "service": "openroots-api", "version": __version__}

    @app.get("/ready", tags=["platform"])
    async def ready() -> dict[str, object]:
        """Readiness. Database/Redis/object-storage probes are added in Phase 2
        together with their clients; until then only configuration is checked and
        each dependency is reported honestly as not_checked."""
        return {
            "status": "ready",
            "checks": {
                "config": "ok",
                "database": "not_checked",
                "redis": "not_checked",
                "object_storage": "not_checked",
            },
        }

    @app.get("/api/v1", tags=["platform"])
    async def api_root() -> dict[str, object]:
        return {
            "name": "open-roots",
            "core_api_version": CORE_API_VERSION,
            "service_version": __version__,
            "environment": settings.environment.value,
        }

    app.include_router(build_api_router(), prefix="/api/v1")

    log.info("app_created", environment=settings.environment.value)
    return app
