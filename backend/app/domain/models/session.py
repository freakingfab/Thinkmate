"""Learning session aggregate: the state of one problem-solving loop.

A :class:`LearningSession` owns the full lifecycle of a single problem — the
problem itself, the ordered attempts, the current hint level, struggle tracking,
and the derived terminal result. State transitions (attempt handling, result
derivation) are owned by the Learning Service; this model is the carrier for
that state.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.domain.enums import HintLevel, LearningMode, SessionResult
from app.domain.models.attempt import Attempt
from app.domain.models.problem import Problem


class LearningSession(BaseModel):
    """A single problem-solving session with a mode, problem, and attempts."""

    id: UUID
    child_id: UUID
    mode: LearningMode
    subject: str
    topic: str
    skill: str
    problem: Problem
    expected_answer: str
    attempts: list[Attempt] = Field(default_factory=list)
    hints_used: int = Field(default=0, ge=0)
    current_hint_level: HintLevel = HintLevel.H0_ENCOURAGE
    consecutive_failures: int = Field(default=0, ge=0)
    final_result: SessionResult = SessionResult.IN_PROGRESS
    explanation: str | None = None
    difficulty: int = Field(default=1, ge=1)
    started_at: datetime
    completed_at: datetime | None = None


__all__ = ["LearningSession"]
