"""Application settings for the ThinkMate backend.

Settings are sourced from environment variables (optionally a local ``.env``
file) via ``pydantic-settings``. Keep configuration centralized here so both the
Learning Engine and the AI Module read from a single, typed source of truth.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application configuration.

    Attributes:
        app_name: Human-readable service name used in the FastAPI app.
        environment: Deployment environment label (e.g. ``local``, ``prod``).
        database_url: Async SQLAlchemy database URL. Defaults to a local SQLite
            database so tests and local runs work without PostgreSQL; production
            supplies an ``asyncpg`` PostgreSQL URL via the environment.
        llm_timeout_seconds: Hard timeout for any LLM_Provider call. On timeout
            the Learning Service falls back to deterministic template hints and
            evaluates open-ended responses as UNCLEAR.
        jwt_secret: Secret used to sign parent auth tokens.
        jwt_expiry_minutes: Lifetime of an issued parent auth token.
    """

    model_config = SettingsConfigDict(
        env_prefix="THINKMATE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ThinkMate Backend"
    environment: str = "local"

    database_url: str = "sqlite+aiosqlite:///./thinkmate.db"

    llm_timeout_seconds: float = 8.0

    jwt_secret: str = "change-me-in-production"
    jwt_expiry_minutes: int = 60 * 24


@lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance.

    Cached so the environment is read once per process; tests can clear the
    cache via ``get_settings.cache_clear()`` when they need fresh values.
    """

    return Settings()
