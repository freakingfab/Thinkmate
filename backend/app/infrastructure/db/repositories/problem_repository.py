"""Persistence access for the ``problems`` table.

A learning session references its problem by foreign key (``problem_id``), so a
selected problem must exist as a row before a session can be created around it.
During the MVP, problems come from the in-memory seed bank rather than a curated
content pipeline, so this repository exposes an idempotent :meth:`ensure`
operation that inserts a seed problem's row if it is not already present.

The seed problems carry stable ids, so ``ensure`` is safe to call repeatedly:
the second call finds the existing row and returns it unchanged. Following the
Learning Engine convention, the repository flushes but never commits — the
Learning Service owns the transaction boundary.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.problem import Problem
from app.infrastructure.db.models.problem import ProblemRow

__all__ = ["ProblemRepository"]


class ProblemRepository:
    """Data-access object for problems, with idempotent seed insertion."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, problem_id: UUID) -> ProblemRow | None:
        """Return the problem row for ``problem_id``, or ``None`` if absent."""

        return await self._session.get(ProblemRow, problem_id)

    async def ensure(self, problem: Problem) -> ProblemRow:
        """Insert ``problem`` as a row if missing, returning the row either way.

        Idempotent on the problem's id: if the row already exists it is returned
        unchanged (seed problems keep stable ids across runs). The taxonomy
        strings (subject/topic/skill) live on the session row, not the problem
        row, so only the problem's own columns are persisted here. Flushes so the
        id is usable as a session FK; the caller commits.
        """

        existing = await self._session.get(ProblemRow, problem.id)
        if existing is not None:
            return existing

        row = ProblemRow(
            id=problem.id,
            skill_id=None,
            kind=problem.kind.value,
            text=problem.text,
            canonical_answer=problem.canonical_answer or None,
            choices=list(problem.choices) if problem.choices is not None else None,
            difficulty=problem.difficulty,
        )
        self._session.add(row)
        await self._session.flush()
        await self._session.refresh(row)
        return row
