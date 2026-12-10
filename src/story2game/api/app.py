"""FastAPI application factory.

uvicorn story2game.api.app:create_app --factory
"""

from __future__ import annotations

import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

import structlog
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from story2game import __version__
from story2game.api.routes import builds, health
from story2game.api.service import BuildService
from story2game.config import PROJECT_ROOT, Settings, get_settings
from story2game.log import configure_logging, get_logger

log = get_logger(__name__)


def _resolve(path: Path) -> Path:
    return path if path.is_absolute() or path.exists() else PROJECT_ROOT / path


def create_app(settings: Settings | None = None, service: BuildService | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.app)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = settings
        app.state.builds = service or BuildService(settings)
        log.info("api_started", env=settings.app.env, llm=settings.llm.provider)
        yield
        app.state.builds.shutdown()

    app = FastAPI(
        title="story2game",
        version=__version__,
        description="Turn microdrama scripts into playable choice games.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.api.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:16]
        structlog.contextvars.bind_contextvars(request_id=request_id)
        start = time.perf_counter()
        try:
            response = await call_next(request)
        finally:
            structlog.contextvars.clear_contextvars()
        response.headers["x-request-id"] = request_id
        if not request.url.path.startswith(("/play", "/examples", "/healthz")):
            log.info(
                "request",
                method=request.method,
                path=request.url.path,
                status=response.status_code,
                ms=round((time.perf_counter() - start) * 1000, 1),
            )
        return response

    app.include_router(health.router)
    app.include_router(builds.router)

    @app.get("/", include_in_schema=False)
    def index() -> RedirectResponse:
        return RedirectResponse("/play/studio.html")

    runtime = _resolve(settings.api.runtime_dir)
    examples = _resolve(settings.api.examples_dir)
    if runtime.is_dir():
        app.mount("/play", StaticFiles(directory=runtime, html=True), name="play")
    if examples.is_dir():
        app.mount("/examples", StaticFiles(directory=examples), name="examples")
    return app
