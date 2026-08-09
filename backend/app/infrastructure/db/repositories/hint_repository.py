"""Persistence access for the ``hints`` table.

A hint records the :class:`HintLevel` served and the validated text shown to the
child. Exactly one hint is persisted per non-correct attempt, in the same
transaction as that attempt (Req 10.2) — the atomicity is enforced by the
session repository's combined operation, which calls this repository without
committing.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import HintLevel
from app.infrastructure.db.models.hint import HintRow

__all__ = ["HintRepository"]


class HintRepository:
    """Data-access object for served hints within a learning session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def persist_hint(
        self, session_id: UUID, level: HintLevel, text: str
    ) -> HintRow:
        """Insert one served-hint row.

        ``level`` is stored as its :class:`HintLevel` integer (0..4). Flushes so
        the generated id is available; the caller controls the transaction so
        the hint commits together with its attempt (Req 10.2).
        """

        row = HintRow(session_id=session_id, level=int(level), text=text)
        self._session.add(row)
        await self._session.flush()
        await self._session.refresh(row)
        return row
