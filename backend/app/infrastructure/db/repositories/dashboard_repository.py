"""Aggregate read queries backing the parent dashboard (Req 12.1, 12.2).

The dashboard is a *read-only projection* over data other parts of the Learning
Engine already write: the per-child/per-topic ``progress`` counters (upserted by
:class:`~app.infrastructure.db.repositories.progress_repository.ProgressRepository`)
and the ``learning_sessions`` / ``attempts`` history. Keeping the raw SQL here —
and the aggregation/labeling in the
:class:`~app.learning_engine.learning.dashboard_service.DashboardService` — mirrors
the rest of the Learning Engine: repositories issue queries, services shape the
result.

Every query is scoped to an explicit set of child ids resolved by the caller from
the authenticated parent (via :class:`ChildRepository`), so this repository never
needs to re-check ownership: it only ever sees children the parent owns.

The queries lean on indexed access paths: ``progress`` is keyed by
``(child_id, topic)`` and sessions/attempts by their ``child_id`` / ``session_id``
foreign keys, so the aggregates stay cheap as history grows.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models.attempt import AttemptRow
from app.infrastructure.db.models.progress import ProgressRow
from app.infrastructure.db.models.session import LearningSessionRow

__all__ = ["DashboardRepository", "RecentSessionRow", "TopicSubject"]


@dataclass(frozen=True)
class TopicSubject:
    """A ``(subject, topic)`` pairing observed in a child's session history.

    ``progress`` rows are keyed by topic only, but the dashboard groups topics
    under their subject. Sessions carry both labels, so this pairing lets the
    service map each progress topic back to the subject it belongs to.
    """

    subject: str
    topic: str


@dataclass(frozen=True)
class RecentSessionRow:
    """A flat projection of a recent session for the activity feed (Req 12.2)."""

    session_id: UUID
    subject: str
    topic: str
    mode: str
    final_result: str
    started_at: datetime


class DashboardRepository:
    """Read-only aggregate queries for the parent dashboard.

    Scoped to a caller-supplied set of ``child_ids`` (already authorized to the
    parent), so it performs no ownership checks itself.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def fetch_progress_rows(
        self, child_ids: Sequence[UUID]
    ) -> list[ProgressRow]:
        """Return every ``progress`` row for the given children (Req 12.1, 12.2).

        These are the per-topic outcome counters the dashboard aggregates into
        overview totals and per-subject/topic strength labels. Returns an empty
        list when the children have no progress yet, so the dashboard renders a
        graceful empty state.
        """

        if not child_ids:
            return []

        result = await self._session.execute(
            select(ProgressRow)
            .where(ProgressRow.child_id.in_(child_ids))
            .order_by(ProgressRow.topic)
        )
        return list(result.scalars().all())

    async def fetch_topic_subjects(
        self, child_ids: Sequence[UUID]
    ) -> list[TopicSubject]:
        """Return the distinct ``(subject, topic)`` pairs seen in sessions.

        Used to attribute each progress topic to its subject, since progress rows
        do not store the subject. Distinct so a topic worked many times yields a
        single pairing.
        """

        if not child_ids:
            return []

        result = await self._session.execute(
            select(LearningSessionRow.subject, LearningSessionRow.topic)
            .where(LearningSessionRow.child_id.in_(child_ids))
            .distinct()
        )
        return [TopicSubject(subject=row.subject, topic=row.topic) for row in result.all()]

    async def count_problems_attempted(self, child_ids: Sequence[UUID]) -> int:
        """Count problems the child actually worked on (Req 12.1).

        A problem is "attempted" when its session has at least one persisted
        attempt, so this counts distinct sessions that own an attempt — sessions
        started but never attempted do not inflate the figure.
        """

        if not child_ids:
            return 0

        result = await self._session.execute(
            select(func.count(func.distinct(AttemptRow.session_id)))
            .select_from(AttemptRow)
            .join(LearningSessionRow, AttemptRow.session_id == LearningSessionRow.id)
            .where(LearningSessionRow.child_id.in_(child_ids))
        )
        return int(result.scalar_one() or 0)

    async def fetch_recent_sessions(
        self, child_ids: Sequence[UUID], *, limit: int = 10
    ) -> list[RecentSessionRow]:
        """Return the most recent sessions for the activity feed (Req 12.2).

        Ordered newest-first by ``started_at`` and capped at ``limit`` so the feed
        stays a short, recent slice rather than the full history.
        """

        if not child_ids:
            return []

        result = await self._session.execute(
            select(
                LearningSessionRow.id,
                LearningSessionRow.subject,
                LearningSessionRow.topic,
                LearningSessionRow.mode,
                LearningSessionRow.final_result,
                LearningSessionRow.started_at,
            )
            .where(LearningSessionRow.child_id.in_(child_ids))
            .order_by(LearningSessionRow.started_at.desc(), LearningSessionRow.id.desc())
            .limit(limit)
        )
        return [
            RecentSessionRow(
                session_id=row.id,
                subject=row.subject,
                topic=row.topic,
                mode=row.mode,
                final_result=row.final_result,
                started_at=row.started_at,
            )
            for row in result.all()
        ]
