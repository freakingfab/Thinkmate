"""Parent-dashboard response models (Req 12).

These are the wire shapes the dashboard endpoint returns. They live in the
domain layer (alongside :mod:`app.domain.dto`) rather than under ``api/schemas``
so the :class:`~app.learning_engine.learning.dashboard_service.DashboardService`
can build and return them directly without the Learning Engine depending on the
API layer (the dependency only ever points inward).

The dashboard is deliberately framed as **learning-behavior indicators**, never
as an intelligence score or a ranking of the child (Req 12.3): there is no
"score", "IQ", "rank", or "percentile" field anywhere in these models. Each
subject/topic instead carries a plain-language :class:`StrengthLabel` derived
from how independently the child has been solving — a supportive signal for a
parent, not a judgement of the child.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field

from app.domain.enums import LearningMode, SessionResult

__all__ = [
    "StrengthLabel",
    "DashboardOverview",
    "TopicProgressView",
    "SubjectProgressView",
    "RecentActivityItem",
    "DashboardResponse",
]


class StrengthLabel(str, Enum):
    """A supportive, plain-language indicator of how a topic is going.

    Deliberately *not* a score or ranking (Req 12.3). It is derived purely from
    the child's own solve counters (how often they solved independently versus
    needing help), so it describes learning behavior rather than ability:

    * ``STRONG`` — mostly solved independently.
    * ``IMPROVING`` — solving with a mix of independence and help.
    * ``NEEDS_PRACTICE`` — mostly needed hints or a guided solution.
    * ``JUST_STARTING`` — not enough solved problems yet to say (graceful empty).
    """

    STRONG = "Strong"
    IMPROVING = "Improving"
    NEEDS_PRACTICE = "Needs practice"
    JUST_STARTING = "Just starting"


class DashboardOverview(BaseModel):
    """Top-line behavior counts across the selected child/children (Req 12.1).

    All four counts are non-negative. ``problems_attempted`` counts problems the
    child actually worked on (sessions with at least one attempt); the three
    solve counts partition problems the child *solved* by how much help was
    needed. ``independent_solve_rate`` is the fraction solved with no hints,
    bounded to ``[0.0, 1.0]`` and ``0.0`` when nothing has been solved (Req 11.1,
    11.2).
    """

    problems_attempted: int = Field(default=0, ge=0)
    solved_independently: int = Field(default=0, ge=0)
    solved_with_hints: int = Field(default=0, ge=0)
    needed_solution: int = Field(default=0, ge=0)
    independent_solve_rate: float = Field(default=0.0, ge=0.0, le=1.0)


class TopicProgressView(BaseModel):
    """Per-topic behavior indicators under a subject (Req 12.2).

    Carries the four raw outcome counters plus a derived :class:`StrengthLabel`.
    ``explanation_success`` is shown separately because it is an explain-your-
    answer win, not a solve outcome, and so is excluded from ``total_solved``.
    """

    topic: str
    solved_independently: int = Field(default=0, ge=0)
    solved_with_hints: int = Field(default=0, ge=0)
    needed_solution: int = Field(default=0, ge=0)
    explanation_success: int = Field(default=0, ge=0)
    total_solved: int = Field(default=0, ge=0)
    strength: StrengthLabel = StrengthLabel.JUST_STARTING


class SubjectProgressView(BaseModel):
    """Per-subject behavior indicators, aggregating its topics (Req 12.2).

    The subject-level counters are the sum of its topics'; ``topics`` lists the
    per-topic breakdown. ``independent_solve_rate`` and ``strength`` summarize
    the subject as a whole from those same counters.
    """

    subject: str
    solved_independently: int = Field(default=0, ge=0)
    solved_with_hints: int = Field(default=0, ge=0)
    needed_solution: int = Field(default=0, ge=0)
    total_solved: int = Field(default=0, ge=0)
    independent_solve_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    strength: StrengthLabel = StrengthLabel.JUST_STARTING
    topics: list[TopicProgressView] = Field(default_factory=list)


class RecentActivityItem(BaseModel):
    """A single recent learning session, for the activity feed (Req 12.2).

    Describes *what* the child worked on and *how* it went — subject/topic, the
    mode, the terminal result, and when it happened — without any evaluative
    scoring of the child.
    """

    session_id: UUID
    subject: str
    topic: str
    mode: LearningMode
    result: SessionResult
    occurred_at: datetime


class DashboardResponse(BaseModel):
    """The full parent dashboard for a child or all of a parent's children.

    Aggregates the overview counts, per-subject/topic progress, and a recent
    activity feed (Req 12.1, 12.2). ``child_id`` is set when the dashboard was
    scoped to a single child via ``?child_id=``; when omitted the dashboard
    aggregates every child owned by the parent.

    By construction this model exposes only supportive behavior indicators and
    never an intelligence score or ranking (Req 12.3).
    """

    parent_id: UUID
    child_id: UUID | None = None
    overview: DashboardOverview = Field(default_factory=DashboardOverview)
    subjects: list[SubjectProgressView] = Field(default_factory=list)
    recent_activity: list[RecentActivityItem] = Field(default_factory=list)
