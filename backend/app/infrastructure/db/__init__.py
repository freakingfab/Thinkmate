"""Database persistence package.

This package owns the SQLAlchemy layer for ThinkMate:

* :mod:`app.infrastructure.db.base` — the declarative ``Base`` and shared,
  cross-dialect column types (UUID, timezone-aware timestamps, string arrays).
* :mod:`app.infrastructure.db.session` — the async engine, ``async_sessionmaker``
  factory, and the ``get_session`` FastAPI dependency.
* :mod:`app.infrastructure.db.models` — the ORM table models, one cohesive module
  per aggregate, all registered on ``Base.metadata``.

These ORM models are the *persistence* representation and are intentionally kept
separate from the Pydantic domain models in :mod:`app.domain.models`. The two are
never conflated: repositories (task 6.3) translate between them.
"""

from app.infrastructure.db.base import Base
from app.infrastructure.db.session import (
    get_engine,
    get_session,
    get_sessionmaker,
)

__all__ = [
    "Base",
    "get_engine",
    "get_sessionmaker",
    "get_session",
]
