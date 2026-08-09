"""Alembic migration environment for the ThinkMate backend.

This env.py is wired into the application rather than standing apart from it:

* ``target_metadata`` is ``Base.metadata`` from
  :mod:`app.infrastructure.db.models`. Importing that package registers all 11
  ORM tables, so autogenerate and ``--sql`` see the complete schema.
* The database URL is sourced from :class:`app.config.Settings`
  (``THINKMATE_DATABASE_URL``), so migrations always run against the same
  database as the app — ``sqlite+aiosqlite`` locally, ``postgresql+asyncpg`` in
  production — with no duplicated configuration in ``alembic.ini``.

Both drivers are async, so online migrations run through an ``AsyncEngine`` and
``connection.run_sync``. ``render_as_batch`` is enabled for SQLite so future
migrations that alter tables work despite SQLite's limited ``ALTER TABLE``.
"""

from __future__ import annotations

import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# Importing the models package registers every table on Base.metadata.
from app.config import get_settings
from app.infrastructure.db.models import Base

# Alembic Config object, providing access to values in alembic.ini.
config = context.config

# Source the URL from application settings so there is a single source of truth.
config.set_main_option("sqlalchemy.url", get_settings().database_url)

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Full schema metadata for autogenerate support.
target_metadata = Base.metadata


def _is_sqlite() -> bool:
    """Return True when the configured URL targets SQLite."""

    url = config.get_main_option("sqlalchemy.url") or ""
    return url.startswith("sqlite")


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (emit SQL without a DBAPI connection)."""

    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=_is_sqlite(),
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Configure the context against a live connection and run migrations."""

    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        render_as_batch=_is_sqlite(),
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Create an async engine and run migrations within a sync-bridged run."""

    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode via the async engine."""

    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
