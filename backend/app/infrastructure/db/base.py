"""Declarative base and cross-dialect column types.

The design targets **PostgreSQL** (UUID primary keys, ``TIMESTAMPTZ`` timestamps,
``TEXT[]`` arrays). To keep local development and tests runnable against SQLite
without diverging from that target, we express the Postgres-native types as
SQLAlchemy types that emit the right DDL per dialect:

* :data:`GUID` — ``sqlalchemy.Uuid`` renders ``UUID`` on PostgreSQL and a portable
  ``CHAR(32)`` elsewhere, while exposing :class:`uuid.UUID` on the Python side.
* :data:`TimestampTZ` — ``DateTime(timezone=True)`` renders ``TIMESTAMPTZ`` on
  PostgreSQL; SQLite stores an ISO string but the Python value stays a
  ``datetime``.
* :data:`StringArray` — ``ARRAY(TEXT)`` on PostgreSQL, transparently falling back
  to a JSON-encoded list on SQLite so ``list[str]`` round-trips on both.

All ORM models inherit from :class:`Base`; importing
:mod:`app.infrastructure.db.models` registers every table on
``Base.metadata``.
"""

from __future__ import annotations

from sqlalchemy import ARRAY, JSON, DateTime, Text, Uuid
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Shared declarative base carrying the project's ``MetaData`` registry."""


# UUID primary keys / foreign keys. ``as_uuid=True`` keeps the Python side typed
# as :class:`uuid.UUID`; the DDL is native ``UUID`` on PostgreSQL, ``CHAR(32)``
# on SQLite and other backends.
GUID = Uuid(as_uuid=True)


def timestamptz() -> DateTime:
    """Return a fresh timezone-aware timestamp type.

    A new instance is returned per column because SQLAlchemy type objects are
    bound to the columns that use them; sharing a single mutable instance across
    many columns is discouraged.
    """

    return DateTime(timezone=True)


def string_array() -> ARRAY:
    """Return a ``TEXT[]`` column type that degrades to JSON on SQLite.

    On PostgreSQL this is a native ``TEXT[]`` array (matching the design schema's
    ``preferred_subjects TEXT[]`` and ``problems.choices TEXT[]``). On SQLite,
    which has no array type, the value is stored as a JSON-encoded list so a
    Python ``list[str]`` round-trips identically on both backends.
    """

    return ARRAY(Text()).with_variant(JSON(), "sqlite")


__all__ = ["Base", "GUID", "timestamptz", "string_array"]
