"""Attempt aggregate: a single child response to a problem.

Each attempt records how it was evaluated, the evaluator's confidence, and the
hint (if any) served *after* it. ``attempt_number`` is 1-based within a session
and, per the design, strictly increasing and gap-free (enforced at persistence /
orchestration time; the model guarantees the 1-based lower bound). Deterministic
evaluations always carry ``confidence == 1.0`` (Req 7.1).
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.domain.enums import AttemptEvaluation, HintLevel


class Attempt(BaseModel):
    """A single child response and its evaluation within a session."""

    attempt_number: int = Field(ge=1)  # 1-based within a session
    child_response: str
    evaluation: AttemptEvaluation
    confidence: float = Field(ge=0.0, le=1.0)
    hint_provided: HintLevel | None = None  # hint served AFTER this attempt, if any
    timestamp: datetime


__all__ = ["Attempt"]
