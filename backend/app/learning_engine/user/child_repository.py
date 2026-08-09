"""Persistence access for child profiles (the ``children`` table).

Kept in its own module (rather than folded into :class:`UserRepository`) so the
two aggregates — parent accounts and child profiles — stay cleanly separated,
mirroring the ``users`` / ``children`` table split in the design schema.

Every method that reads a child is *scoped to a parent*: there is no unscoped
"get by id" here. That is a deliberate authorization guardrail — the service
can only ever look up a child through the parent that owns it (Req 2.5, 2.6,
2.7), so a parent can never reach another parent's children.

Following the Learning Engine convention, the repository flushes but does not
commit: transaction control stays with the caller.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models.child import ChildRow


class ChildRepository:
    """Data-access object for child profiles, always scoped to a parent."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        *,
        parent_id: UUID,
        nickname: str,
        age: int,
        grade: int,
        preferred_subjects: list[str],
    ) -> ChildRow:
        """Insert a child row under ``parent_id`` and flush for its generated id.

        Only the minimal, non-PII fields are stored (Req 2.4). Flushing (not
        committing) makes ``row.id``/``row.created_at`` available while leaving
        the enclosing transaction open for the caller to commit.
        """

        row = ChildRow(
            parent_id=parent_id,
            nickname=nickname,
            age=age,
            grade=grade,
            preferred_subjects=list(preferred_subjects),
        )
        self._session.add(row)
        await self._session.flush()
        await self._session.refresh(row)
        return row

    async def list_by_parent(self, parent_id: UUID) -> list[ChildRow]:
        """Return every child scoped to ``parent_id`` (Req 2.5).

        The ``WHERE parent_id = :parent_id`` filter is what guarantees the list
        contains only that parent's children; results are ordered by creation
        time for a stable, predictable ordering.
        """

        result = await self._session.execute(
            select(ChildRow)
            .where(ChildRow.parent_id == parent_id)
            .order_by(ChildRow.created_at, ChildRow.id)
        )
        return list(result.scalars().all())

    async def get_by_id_scoped_to_parent(
        self, *, parent_id: UUID, child_id: UUID
    ) -> ChildRow | None:
        """Return the child ``child_id`` only if it belongs to ``parent_id``.

        Returns ``None`` when the child does not exist *or* is owned by a
        different parent — the two cases are indistinguishable by design so one
        parent cannot probe for another's children (Req 2.6, 2.7). The scoping
        lives in the query itself (both ids in the ``WHERE`` clause) rather than
        being checked after an unscoped fetch.
        """

        result = await self._session.execute(
            select(ChildRow).where(
                ChildRow.id == child_id,
                ChildRow.parent_id == parent_id,
            )
        )
        return result.scalar_one_or_none()


__all__ = ["ChildRepository"]
