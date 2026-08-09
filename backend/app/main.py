"""FastAPI application entry point / app factory for the ThinkMate backend.

The backend is organized into two clearly separated concerns:

* ``app.learning_engine`` — the deterministic core that owns pedagogical
  strategy (users, learning loop, hint selection, evaluation orchestration).
* ``app.ai_module`` — the isolated, provider-agnostic natural-language layer.

This module wires them into a single FastAPI application. Routers are added by
later tasks; for now :func:`create_app` establishes the app instance and a
health check so the entry point is verifiable end to end.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.errors import register_exception_handlers
from app.api.routers import (
    ai_router,
    children_router,
    dashboard_router,
    parents_router,
    sessions_router,
)
from app.config import Settings, get_settings


@asynccontextmanager
async def _lifespan(app: FastAPI):
    """Ensure the schema exists for local/dummy runs.

    Production manages the schema with Alembic migrations, but for local running
    and ad-hoc SQLite databases there may be no migration step. On startup we
    create any missing tables from ``Base.metadata`` so the app is usable out of
    the box; ``create_all`` is a no-op for tables that already exist, so it never
    fights an Alembic-managed database. Importing the models package registers
    every table on the metadata before we create them.
    """

    from app.infrastructure.db import models  # noqa: F401  (registers tables)
    from app.infrastructure.db.base import Base
    from app.infrastructure.db.session import get_engine

    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application.

    Args:
        settings: Optional settings override, primarily for tests. When omitted
            the cached process settings are used.

    Returns:
        A configured :class:`fastapi.FastAPI` instance.
    """

    settings = settings or get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        summary="Deterministic Learning Engine + isolated AI Module.",
        lifespan=_lifespan,
    )

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        """Liveness probe."""

        return {"status": "ok", "environment": settings.environment}

    # Learning Engine routers under the /api prefix.
    app.include_router(parents_router)
    app.include_router(children_router)
    app.include_router(sessions_router)
    app.include_router(dashboard_router)

    # The isolated AI Module router under the /ai prefix. It is mounted here but
    # kept separable (its own router + transport schemas) so the AI Engine could
    # later run as a standalone FastAPI app without touching the Learning Engine.
    app.include_router(ai_router)

    # Translate Learning Engine / User Service domain errors into HTTP statuses.
    register_exception_handlers(app)

    return app


app = create_app()


def run() -> None:
    """Console-script entry point: run the development server."""

    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
