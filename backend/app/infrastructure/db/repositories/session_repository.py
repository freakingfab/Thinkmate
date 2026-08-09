"""Persistence access for the ``learning_sessions`` aggregate.

This repository is the workhorse of the learning loop's persistence. It:

* creates a session row around a selected problem,
* loads a session with its problem and attempts eager-loaded and hands back a
  fully hydrated domain :class:`LearningSession` (via :mod:`mappers`),
* syncs mutable session state (hint level, struggle counters, result,
  completion) back to the row, and
* exposes the **single-transaction** attempt+hint+``hints_used`` operation the
  Attempt Handling Orchestration requires (Req 10.2).

Consistent with the rest of the Learning Engine, methods flush but never commit:
the Learning Service (task 11) owns the transaction boundary, so a whole attempt
handling — attempt row, hint row, and the ``hints_used`` increment — commits as
one unit.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.enums import AttemptEvaluation, HintLevel, LearningMode
from app.domain.models.session import LearningSession
from app.infrastructure.db.mappers import session_row_to_domain
from app.infrastructure.db.models.attempt import AttemptRow
from app.infrastructure.db.models.hint import HintRow
from app.infrastructure.db.models.session import LearningSessionRow
from app.infrastructure.db.repositories.attempt_repository import AttemptRepository
from app.infrastructure.db.repositories.hint_repository import HintRepository

__all__ = ["SessionRepository", "PersistedAttempt"]


class PersistedAttempt:
    """Result of an atomic attempt-and-hint persistence.

    Carries the persisted attempt row and the optional hint row (``None`` on the
    CORRECT short-circuit, where no hint is served). Lightweight on purpose — the
    Learning Service reads ids/levels off it without another query.
    """

    __slots__ = ("attempt", "hint")

    def __init__(self, attempt: AttemptRow, hint: HintRow | None) -> None:
        self.attempt = attempt
        self.hint = hint


class SessionRepository:
    """Data-access object for learning sessions and their attempt handling."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._attempts = AttemptRepository(session)
        self._hints = HintRepository(session)

    async def create_session(
        self,
        *,
        child_id: UUID,
        mode: LearningMode,
        subject: str,
        topic: str,
        skill: str,
        problem_id: UUID,
        expected_answer: str,
        difficulty: int = 1,
    ) -> LearningSessionRow:
        """Insert a new ``InProgress`` session row around a selected problem.

        Counters (``hints_used``, ``consecutive_failures``) and
        ``current_hint_level`` take their column defaults (0 / H0). Flushes so
        the generated id and ``started_at`` are readable; the caller commits.
        """

        row = LearningSessionRow(
            child_id=child_id,
            mode=mode.value,
            subject=subject,
            topic=topic,
            skill=skill,
            problem_id=problem_id,
            expected_answer=expected_answer,
            difficulty=difficulty,
        )
        self._session.add(row)
        await self._session.flush()
        await self._session.refresh(row)
        return row

    async def _load_row(self, session_id: UUID) -> LearningSessionRow | None:
        """Load a session row with its problem and ordered attempts eager-loaded.

        Eager loading avoids lazy-load I/O on an async session (which is not
        supported) and gives the mapper everything it needs to build the domain
        object in one pass.
        """

        # ``populate_existing`` forces the query to overwrite the attributes of
        # any instance already in the session's identity map. Without it, a
        # session row loaded earlier in the transaction would hand back its
        # stale (previously loaded) ``attempts`` collection — inserts made via
        # the FK do not append to an already-loaded relationship. This keeps
        # ``load_session`` authoritative: it always reflects the current DB
        # state, including attempts persisted since the last load.
        result = await self._session.execute(
            select(LearningSessionRow)
            .where(LearningSessionRow.id == session_id)
            .options(
                selectinload(LearningSessionRow.problem),
                selectinload(LearningSessionRow.attempts),
            )
            .execution_options(populate_existing=True)
        )
        return result.scalar_one_or_none()

    async def load_session(self, session_id: UUID) -> LearningSession | None:
        """Load and hydrate a domain :class:`LearningSession`, or ``None``.

        Returns the fully reconstructed domain aggregate (problem + ordered
        attempts + derived state), or ``None`` if the id is unknown.
        """

        row = await self._load_row(session_id)
        if row is None:
            return None
        return session_row_to_domain(row)

    async def update_session_state(self, session: LearningSession) -> LearningSessionRow:
        """Sync the mutable session-state fields from a domain model to its row.

        Persists the fields the orchestration mutates during a loop — hint level,
        struggle counters, hints_used, terminal result, completion, and
        explanation. Does not touch attempts/hints (those are inserted via
        :meth:`persist_attempt_with_hint`). Flushes; the caller commits.

        :raises ValueError: if the session row does not exist.
        """

        row = await self._session.get(LearningSessionRow, session.id)
        if row is None:
            raise ValueError(f"learning_session {session.id} not found")

        row.hints_used = session.hints_used
        row.current_hint_level = int(session.current_hint_level)
        row.consecutive_failures = session.consecutive_failures
        row.final_result = session.final_result.value
        row.explanation = session.explanation
        row.difficulty = session.difficulty
        row.completed_at = session.completed_at
        await self._session.flush()
        return row

    async def persist_attempt_with_hint(
        self,
        session_id: UUID,
        *,
        child_response: str,
        evaluation: AttemptEvaluation,
        confidence: float,
        hint_level: HintLevel | None = None,
        hint_text: str | None = None,
    ) -> PersistedAttempt:
        """Persist an attempt and (for non-correct answers) its hint atomically.

        This is the persistence half of the Attempt Handling Orchestration and
        the guarantee behind Req 10.2: within the **one** transaction the caller
        controls, it

        1. inserts the attempt with the next gap-free ``attempt_number``
           (Req 10.1), stamping ``hint_provided`` with the served level,
        2. inserts exactly one hint row, and
        3. increments the session's ``hints_used`` by 1.

        When ``hint_level`` is ``None`` (the CORRECT short-circuit), no hint is
        written and ``hints_used`` is left unchanged. The method flushes but does
        not commit, so the whole unit lands atomically when the caller commits.

        :raises ValueError: if a hint level is given without hint text (or vice
            versa), or if the session row does not exist.
        """

        if (hint_level is None) != (hint_text is None):
            raise ValueError("hint_level and hint_text must be provided together")

        attempt = await self._attempts.persist_attempt(
            session_id,
            child_response=child_response,
            evaluation=evaluation,
            confidence=confidence,
            hint_provided=hint_level,
        )

        hint: HintRow | None = None
        if hint_level is not None and hint_text is not None:
            hint = await self._hints.persist_hint(session_id, hint_level, hint_text)

            row = await self._session.get(LearningSessionRow, session_id)
            if row is None:
                raise ValueError(f"learning_session {session_id} not found")
            row.hints_used += 1
            row.current_hint_level = int(hint_level)
            await self._session.flush()

        return PersistedAttempt(attempt=attempt, hint=hint)
