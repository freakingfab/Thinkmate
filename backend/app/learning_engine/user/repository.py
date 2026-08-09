"""Persistence access for parent accounts (the ``users`` table).

Wraps every DB read/write the User Service needs so the service layer never
issues raw SQL or touches the ORM directly. This keeps persistence swappable and
the service focused on policy (uniqueness checks, hashing, token issuance).

The repository does not commit: transaction control stays with the caller so a
single request can span multiple operations in one transaction, consistent with
the rest of the Learning Engine.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models.user import UserRow


class UserRepository:
    """Data-access object for parent accounts."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_email(self, email: str) -> UserRow | None:
        """Return the parent row for ``email``, or ``None`` if unregistered."""

        result = await self._session.execute(
            select(UserRow).where(UserRow.email == email)
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, parent_id: UUID) -> UserRow | None:
        """Return the parent row for ``parent_id``, or ``None`` if not found."""

        return await self._session.get(UserRow, parent_id)

    async def create(self, email: str, password_hash: str) -> UserRow:
        """Insert a new parent row and flush so its generated id is available.

        Flushing (not committing) sends the INSERT so the caller can read
        ``row.id``/``row.created_at`` while leaving the enclosing transaction
        open for the caller to commit.
        """

        row = UserRow(email=email, password_hash=password_hash)
        self._session.add(row)
        await self._session.flush()
        await self._session.refresh(row)
        return row


__all__ = ["UserRepository"]
