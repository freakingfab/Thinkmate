"""Persistence access for the ``attempts`` table.

The one non-trivial responsibility here is assigning ``attempt_number``: the
design requires it to be **strictly increasing and gap-free** within a session
(Req 10.1). Rather than trusting the caller to pass a number, the repository
derives the next one from the current maximum for the session, so numbering
stays correct regardless of how the caller tracks in-memory state. The
``UNIQUE (session_id, attempt_number)`` constraint is the database-level backstop
that makes a duplicate number impossible.

Following the Learning Engine convention, the repository flushes (so the caller
can read the generated id) but never commits — the Learning Service owns the
transaction boundary so an attempt and its hint land in one transaction (Req
10.2).
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import AttemptEvaluation, HintLevel
from app.infrastructure.db.models.attempt import AttemptRow

__all__ = ["AttemptRepository"]


class AttemptRepository:
    """Data-access object for attempts within a learning session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def next_attempt_number(self, session_id: UUID) -> int:
        """Return the next gap-free, strictly-increasing attempt number.

        Computed as ``max(attempt_number) + 1`` for the session (``1`` for the
        first attempt). Using the persisted maximum — not an in-memory count —
        guarantees the sequence stays gap-free and strictly increasing even
        across separate requests (Req 10.1).
        """

        result = await self._session.execute(
            select(func.max(AttemptRow.attempt_number)).where(
                AttemptRow.session_id == session_id
            )
        )
        current_max = result.scalar_one_or_none()
        return 1 if current_max is None else current_max + 1

    async def persist_attempt(
        self,
        session_id: UUID,
        *,
        child_response: str,
        evaluation: AttemptEvaluation,
        confidence: float,
        hint_provided: HintLevel | None = None,
    ) -> AttemptRow:
        """Insert one attempt with the next auto-assigned attempt number.

        The ``attempt_number`` is derived here (never supplied by the caller) to
        keep numbering strictly increasing and gap-free (Req 10.1). Deterministic
        evaluations pass ``confidence=1.0`` (Req 10.7). Flushes so the caller can
        read the row's id while leaving the transaction open for the caller to
        commit.
        """

        row = AttemptRow(
            session_id=session_id,
            attempt_number=await self.next_attempt_number(session_id),
            child_response=child_response,
            evaluation=evaluation.value,
            confidence=confidence,
            hint_provided=int(hint_provided) if hint_provided is not None else None,
        )
        self._session.add(row)
        await self._session.flush()
        await self._session.refresh(row)
        return row
