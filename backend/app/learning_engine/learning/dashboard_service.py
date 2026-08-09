"""Parent Dashboard service — aggregates a child's learning behavior (Req 12).

This service builds the parent-facing :class:`DashboardResponse` from data the
rest of the Learning Engine already writes: the per-child/per-topic ``progress``
counters and the ``learning_sessions`` / ``attempts`` history. It is the
aggregation + labeling half of the dashboard feature; the raw queries live in
:class:`~app.infrastructure.db.repositories.dashboard_repository.DashboardRepository`.

Responsibilities:

* **Authorization (Req 12.4).** The dashboard is always scoped to children the
  authenticated parent owns. When a ``child_id`` is supplied it must resolve to a
  child of that parent, otherwise :class:`ChildProfileNotFoundError` is raised
  (mapped to an authorization error by the API layer). When no ``child_id`` is
  supplied the dashboard aggregates exactly the parent's own children — a parent
  can never see another account's activity.
* **Aggregation (Req 12.1, 12.2).** Progress rows become per-topic views grouped
  under their subject; overview totals sum the solve counters; the Independent
  Solve Rate is computed with the shared pure function
  :func:`compute_independent_solve_rate` (Req 11.1-11.3). Recent sessions become
  the activity feed.
* **Behavior indicators, never a score (Req 12.3).** Each subject/topic gets a
  plain-language :class:`StrengthLabel` derived only from solve counters. Nothing
  here is framed as an intelligence score, ranking, or percentile.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.dashboard import (
    DashboardOverview,
    DashboardResponse,
    RecentActivityItem,
    StrengthLabel,
    SubjectProgressView,
    TopicProgressView,
)
from app.domain.enums import LearningMode, SessionResult
from app.infrastructure.db.models.progress import ProgressRow
from app.infrastructure.db.repositories.dashboard_repository import (
    DashboardRepository,
    RecentSessionRow,
)
from app.learning_engine.learning.progress import (
    ChildProgress,
    TopicProgress,
    compute_independent_solve_rate,
)
from app.learning_engine.user.child_repository import ChildRepository
from app.learning_engine.user.errors import ChildProfileNotFoundError

__all__ = ["DashboardService"]

# A subject/topic needs at least this many solved problems before we describe its
# strength; below it we say "just starting" rather than over-reading a tiny sample.
_MIN_SOLVED_FOR_LABEL = 3

# Independent-solve-rate thresholds separating the strength bands. These describe
# learning *behavior* (how independently the child solved), never ability.
_STRONG_THRESHOLD = 0.7
_IMPROVING_THRESHOLD = 0.4

# Fallback subject bucket for a progress topic never seen in a session (should be
# rare; progress is written from sessions). Keeps such a topic visible rather
# than dropping it silently.
_UNCATEGORIZED_SUBJECT = "Other"


def _strength_for(total_solved: int, independent_rate: float) -> StrengthLabel:
    """Derive a supportive strength label from solve counters only (Req 12.3).

    Purely a function of how many problems were solved and how independently —
    not a score or ranking. Below :data:`_MIN_SOLVED_FOR_LABEL` solves there is
    too little signal, so the topic is "just starting".
    """

    if total_solved < _MIN_SOLVED_FOR_LABEL:
        return StrengthLabel.JUST_STARTING
    if independent_rate >= _STRONG_THRESHOLD:
        return StrengthLabel.STRONG
    if independent_rate >= _IMPROVING_THRESHOLD:
        return StrengthLabel.IMPROVING
    return StrengthLabel.NEEDS_PRACTICE


class DashboardService:
    """Builds the parent dashboard, scoped to the authenticated parent's children.

    Takes an :class:`AsyncSession`; its repositories are constructed internally so
    callers only supply a session, mirroring the User/Learning services. Each is
    injectable for tests.
    """

    def __init__(
        self,
        session: AsyncSession,
        *,
        dashboard_repository: DashboardRepository | None = None,
        child_repository: ChildRepository | None = None,
    ) -> None:
        self._session = session
        self._dashboard = dashboard_repository or DashboardRepository(session)
        self._children = child_repository or ChildRepository(session)

    async def get_dashboard(
        self, parent_id: UUID, *, child_id: UUID | None = None
    ) -> DashboardResponse:
        """Assemble the dashboard for one child or all of the parent's children.

        Resolves the in-scope child ids (enforcing ownership — Req 12.4), fetches
        the progress rows, recent sessions, and attempted-problem count, and
        shapes them into the :class:`DashboardResponse` of behavior indicators
        (Req 12.1, 12.2, 12.3). With no data every structure is returned
        zeroed/empty so the dashboard renders gracefully.

        :raises ChildProfileNotFoundError: if ``child_id`` is not owned by the
            parent (indistinguishable from a missing child, so cross-account
            access is never confirmed — Req 12.4).
        """

        child_ids = await self._resolve_child_ids(parent_id, child_id)

        progress_rows = await self._dashboard.fetch_progress_rows(child_ids)
        topic_subjects = await self._dashboard.fetch_topic_subjects(child_ids)
        attempted = await self._dashboard.count_problems_attempted(child_ids)
        recent = await self._dashboard.fetch_recent_sessions(child_ids)

        topic_to_subject = {ts.topic: ts.subject for ts in topic_subjects}

        overview = self._build_overview(progress_rows, attempted)
        subjects = self._build_subjects(progress_rows, topic_to_subject)
        recent_activity = [self._to_activity_item(r) for r in recent]

        return DashboardResponse(
            parent_id=parent_id,
            child_id=child_id,
            overview=overview,
            subjects=subjects,
            recent_activity=recent_activity,
        )

    async def _resolve_child_ids(
        self, parent_id: UUID, child_id: UUID | None
    ) -> list[UUID]:
        """Return the authorized child ids for the request (Req 12.4).

        A supplied ``child_id`` must belong to ``parent_id`` — otherwise
        :class:`ChildProfileNotFoundError` (the query is parent-scoped, so a
        foreign or missing child both resolve to ``None``). With no ``child_id``
        the dashboard covers every child the parent owns.
        """

        if child_id is not None:
            child = await self._children.get_by_id_scoped_to_parent(
                parent_id=parent_id, child_id=child_id
            )
            if child is None:
                raise ChildProfileNotFoundError(child_id)
            return [child.id]

        children = await self._children.list_by_parent(parent_id)
        return [child.id for child in children]

    @staticmethod
    def _build_overview(
        progress_rows: list[ProgressRow], attempted: int
    ) -> DashboardOverview:
        """Sum solve counters into the top-line overview (Req 12.1)."""

        child_progress = ChildProgress.from_topics(
            TopicProgress(
                topic=row.topic,
                solved_independent=row.solved_independent,
                solved_with_hints=row.solved_with_hints,
                needed_solution=row.needed_solution,
                explanation_success=row.explanation_success,
            )
            for row in progress_rows
        )

        return DashboardOverview(
            problems_attempted=attempted,
            solved_independently=child_progress.solved_independent,
            solved_with_hints=child_progress.solved_with_hints,
            needed_solution=child_progress.needed_solution,
            independent_solve_rate=compute_independent_solve_rate(child_progress),
        )

    def _build_subjects(
        self,
        progress_rows: list[ProgressRow],
        topic_to_subject: dict[str, str],
    ) -> list[SubjectProgressView]:
        """Group per-topic progress under subjects with strength labels (Req 12.2)."""

        # subject -> topic -> aggregated TopicProgress
        grouped: dict[str, dict[str, TopicProgress]] = {}
        for row in progress_rows:
            subject = topic_to_subject.get(row.topic, _UNCATEGORIZED_SUBJECT)
            topics = grouped.setdefault(subject, {})
            existing = topics.get(row.topic)
            if existing is None:
                topics[row.topic] = TopicProgress(
                    topic=row.topic,
                    solved_independent=row.solved_independent,
                    solved_with_hints=row.solved_with_hints,
                    needed_solution=row.needed_solution,
                    explanation_success=row.explanation_success,
                )
            else:
                # A topic name shared across children (all-children view) folds
                # into one aggregated row.
                existing.solved_independent += row.solved_independent
                existing.solved_with_hints += row.solved_with_hints
                existing.needed_solution += row.needed_solution
                existing.explanation_success += row.explanation_success

        subjects: list[SubjectProgressView] = []
        for subject in sorted(grouped):
            topic_views = [
                self._to_topic_view(tp)
                for _, tp in sorted(grouped[subject].items())
            ]
            subject_progress = ChildProgress.from_topics(grouped[subject].values())
            rate = compute_independent_solve_rate(subject_progress)
            subjects.append(
                SubjectProgressView(
                    subject=subject,
                    solved_independently=subject_progress.solved_independent,
                    solved_with_hints=subject_progress.solved_with_hints,
                    needed_solution=subject_progress.needed_solution,
                    total_solved=subject_progress.total_solved,
                    independent_solve_rate=rate,
                    strength=_strength_for(subject_progress.total_solved, rate),
                    topics=topic_views,
                )
            )
        return subjects

    @staticmethod
    def _to_topic_view(topic: TopicProgress) -> TopicProgressView:
        """Map an aggregated :class:`TopicProgress` to its dashboard view."""

        child_progress = ChildProgress(
            solved_independent=topic.solved_independent,
            solved_with_hints=topic.solved_with_hints,
            needed_solution=topic.needed_solution,
            explanation_success=topic.explanation_success,
        )
        rate = compute_independent_solve_rate(child_progress)
        return TopicProgressView(
            topic=topic.topic,
            solved_independently=topic.solved_independent,
            solved_with_hints=topic.solved_with_hints,
            needed_solution=topic.needed_solution,
            explanation_success=topic.explanation_success,
            total_solved=topic.total_solved,
            strength=_strength_for(topic.total_solved, rate),
        )

    @staticmethod
    def _to_activity_item(row: RecentSessionRow) -> RecentActivityItem:
        """Map a recent-session projection to a feed item (Req 12.2)."""

        return RecentActivityItem(
            session_id=row.session_id,
            subject=row.subject,
            topic=row.topic,
            mode=LearningMode(row.mode),
            result=SessionResult(row.final_result),
            occurred_at=row.started_at,
        )
