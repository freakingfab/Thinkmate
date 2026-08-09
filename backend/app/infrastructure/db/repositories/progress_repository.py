"""Persistence access for the ``progress`` table.

Progress is a single row per ``(child_id, topic)`` pair — enforced by the
``UNIQUE (child_id, topic)`` constraint (Req 11.4) — carrying the four outcome
counters that feed the Independent Solve Rate and the parent dashboard. The
repository exposes an *upsert* that creates the row on first sight and thereafter
increments counters in place, so a child's history for a topic accumulates on one
row rather than spawning duplicates.

Following the Learning Engine convention, the repository flushes but never
commits; the caller owns the transaction.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import SessionResult
from app.infrastructure.db.models.progress import ProgressRow

__all__ = ["ProgressRepository"]

# Maps a terminal solved result to the progress counter it increments. Non-solve
# results (IN_PROGRESS, ABANDONED) are intentionally absent — they move nothing.
_RESULT_TO_FIELD: dict[SessionResult, str] = {
    SessionResult.SOLVED_INDEPENDENTLY: "solved_independent",
    SessionResult.SOLVED_WITH_HINTS: "solved_with_hints",
    SessionResult.NEEDED_SOLUTION: "needed_solution",
}


class ProgressRepository:
    """Data-access object for per-child, per-topic progress counters."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, child_id: UUID, topic: str) -> ProgressRow | None:
        """Return the progress row for ``(child_id, topic)`` or ``None``."""

        result = await self._session.execute(
            select(ProgressRow).where(
                ProgressRow.child_id == child_id, ProgressRow.topic == topic
            )
        )
        return result.scalar_one_or_none()

    async def _get_or_create(self, child_id: UUID, topic: str) -> ProgressRow:
        """Return the existing row for the pair, creating a zeroed one if absent.

        The new row is flushed so subsequent increments operate on a persisted
        row; the UNIQUE (child_id, topic) constraint guarantees a single row per
        pair (Req 11.4).
        """

        row = await self.get(child_id, topic)
        if row is None:
            row = ProgressRow(
                child_id=child_id,
                topic=topic,
                solved_independent=0,
                solved_with_hints=0,
                needed_solution=0,
                explanation_success=0,
            )
            self._session.add(row)
            await self._session.flush()
        return row

    async def upsert_result(
        self, child_id: UUID, topic: str, result: SessionResult
    ) -> ProgressRow:
        """Increment the solve counter matching ``result`` on the topic row.

        Creates the ``(child_id, topic)`` row on first sight, then increments the
        counter for the given terminal result (Req 11.4). Non-solve results
        (``IN_PROGRESS``/``ABANDONED``) leave every counter unchanged. Flushes so
        the updated values are readable; the caller commits.
        """

        row = await self._get_or_create(child_id, topic)
        field = _RESULT_TO_FIELD.get(result)
        if field is not None:
            setattr(row, field, getattr(row, field) + 1)
            await self._session.flush()
        return row

    async def record_explanation_success(
        self, child_id: UUID, topic: str
    ) -> ProgressRow:
        """Increment the explanation-success counter for the topic (Req 11.4).

        Upserts the ``(child_id, topic)`` row and bumps ``explanation_success``,
        which is tracked separately from solve outcomes.
        """

        row = await self._get_or_create(child_id, topic)
        row.explanation_success += 1
        await self._session.flush()
        return row
