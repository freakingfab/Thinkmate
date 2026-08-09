"""Problem aggregate: the unit of work a child attempts to solve.

A :class:`Problem` carries everything the deterministic Evaluation Orchestrator
needs to grade an attempt (``kind`` + ``canonical_answer`` + ``choices``) and the
seed :class:`HintTemplate` phrasing the AI Module falls back to when the LLM is
unavailable or its output fails validation.
"""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field

from app.domain.enums import HintLevel, ProblemKind


class HintTemplate(BaseModel):
    """A deterministic seed phrasing for a single hint level.

    These are the ground-truth fallbacks the AI Module substitutes when LLM
    output leaks the canonical answer below H4, goes off-topic, or the provider
    times out (design "AI module unavailable" scenario, Req 16.4).
    """

    level: HintLevel
    text: str


class Problem(BaseModel):
    """A single problem presented within a learning session."""

    id: UUID
    kind: ProblemKind
    subject: str
    topic: str
    skill: str
    text: str
    canonical_answer: str  # e.g. "40" or "B"
    choices: list[str] | None = None  # populated for MultipleChoice
    difficulty: int = Field(default=1, ge=1)
    hint_templates: list[HintTemplate] = Field(default_factory=list)


__all__ = ["Problem", "HintTemplate"]
