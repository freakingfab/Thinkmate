"""Async engine, session factory, and the ``get_session`` dependency.

Everything reads its database URL from :class:`app.config.Settings`, so the same
code path works against local/test SQLite (``sqlite+aiosqlite``) and production
PostgreSQL (``postgresql+asyncpg``) with no changes.

The engine and sessionmaker are created lazily and cached per process so the
connection pool is shared. Tests can reset the cache via
``get_engine.cache_clear()`` / ``get_sessionmaker.cache_clear()`` after pointing
``THINKMATE_DATABASE_URL`` at a fresh database.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from functools import lru_cache

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings


@lru_cache
def get_engine() -> AsyncEngine:
    """Return a cached async engine built from the configured database URL.

    ``pool_pre_ping`` keeps pooled connections healthy across idle periods,
    which matters for the long-lived PostgreSQL pool in production. SQLite URLs
    ignore pooling semantics, so the same call is safe locally.
    """

    settings = get_settings()
    return create_async_engine(
        settings.database_url,
        pool_pre_ping=True,
        future=True,
    )


@lru_cache
def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    """Return a cached ``async_sessionmaker`` bound to the engine.

    ``expire_on_commit=False`` keeps ORM instances usable after commit (so a
    request handler can still read a persisted row's attributes), which is the
    conventional setting for async web handlers.
    """

    return async_sessionmaker(
        bind=get_engine(),
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )


async def get_session() -> AsyncIterator[AsyncSession]:
    """Yield an :class:`AsyncSession`, closing it when the caller is done.

    Designed as a FastAPI dependency (``Depends(get_session)``). The session is
    always closed; transaction control (commit/rollback) is owned by the
    repositories that use it so a single request can span multiple operations in
    one transaction (Req 10.2).
    """

    sessionmaker = get_sessionmaker()
    async with sessionmaker() as session:
        yield session


__all__ = ["get_engine", "get_sessionmaker", "get_session"]
