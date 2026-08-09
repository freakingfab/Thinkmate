"""Translation between ORM rows and Pydantic domain models.

Persistence rows (:mod:`app.infrastructure.db.models`) and domain models
(:mod:`app.domain.models`) are deliberately kept separate — the ORM is the
*storage* view, the domain models are the *engine* view. This module is the one
place that converts between them, so query/write logic in the repositories stays
free of field-by-field mapping noise.

The mapping is intentionally one-directional per use:

* ``*_row_to_domain`` — hydrate a domain model from a loaded ORM row (reads).
* the repositories write ORM rows directly from domain values, so there is no
  ``domain_to_row`` here; keeping writes in the repository avoids constructing
  detached rows that the session would have to merge.

Wire values round-trip through the enums (``ProblemKind("MathNumeric")`` etc.),
matching the exact string values persisted in the ``TEXT`` columns.
"""

from __future__ import annotations

from app.domain.enums import (
    AttemptEvaluation,
    HintLevel,
    LearningMode,
    ProblemKind,
    SessionResult,
)
from app.domain.models.attempt import Attempt
from app.domain.models.problem import Problem
from app.domain.models.session import LearningSession
from app.infrastructure.db.models.attempt import AttemptRow
from app.infrastructure.db.models.problem import ProblemRow
from app.infrastructure.db.models.session import LearningSessionRow

__all__ = [
    "attempt_row_to_domain",
    "problem_row_to_domain",
    "session_row_to_domain",
]


def attempt_row_to_domain(row: AttemptRow) -> Attempt:
    """Hydrate a domain :class:`Attempt` from an ``attempts`` row.

    The ``evaluation`` TEXT column stores the :class:`AttemptEvaluation` wire
    value and ``hint_provided`` stores the :class:`HintLevel` integer (or NULL
    when the attempt served no hint — the CORRECT short-circuit path).
    """

    return Attempt(
        attempt_number=row.attempt_number,
        child_response=row.child_response,
        evaluation=AttemptEvaluation(row.evaluation),
        confidence=row.confidence,
        hint_provided=HintLevel(row.hint_provided) if row.hint_provided is not None else None,
        timestamp=row.created_at,
    )


def problem_row_to_domain(row: ProblemRow) -> Problem:
    """Hydrate a domain :class:`Problem` from a ``problems`` row.

    ``canonical_answer`` is nullable for OpenEnded problems; the domain model
    requires a string, so a missing answer maps to an empty string. Seed
    ``hint_templates`` are not persisted in the ``problems`` table, so they
    default to empty — the AI Module supplies template fallbacks at runtime.
    """

    return Problem(
        id=row.id,
        kind=ProblemKind(row.kind),
        subject="",
        topic="",
        skill="",
        text=row.text,
        canonical_answer=row.canonical_answer or "",
        choices=row.choices,
        difficulty=row.difficulty,
    )


def session_row_to_domain(row: LearningSessionRow) -> LearningSession:
    """Hydrate a domain :class:`LearningSession` from a fully loaded row.

    ``row`` must have its ``problem`` and ``attempts`` relationships loaded
    (the repository eager-loads them). The taxonomy strings (subject/topic/skill)
    are carried on the session row itself, so the reconstructed
    :class:`Problem` inherits them for a coherent domain object.

    :raises ValueError: if the session has no associated problem row; a session
        is always created around a selected problem.
    """

    if row.problem is None:
        raise ValueError(f"learning_session {row.id} has no associated problem")

    problem = problem_row_to_domain(row.problem)
    # The session row owns the authoritative taxonomy labels for this loop.
    problem = problem.model_copy(
        update={"subject": row.subject, "topic": row.topic, "skill": row.skill}
    )

    return LearningSession(
        id=row.id,
        child_id=row.child_id,
        mode=LearningMode(row.mode),
        subject=row.subject,
        topic=row.topic,
        skill=row.skill,
        problem=problem,
        expected_answer=row.expected_answer or "",
        attempts=[attempt_row_to_domain(a) for a in row.attempts],
        hints_used=row.hints_used,
        current_hint_level=HintLevel(row.current_hint_level),
        consecutive_failures=row.consecutive_failures,
        final_result=SessionResult(row.final_result),
        explanation=row.explanation,
        difficulty=row.difficulty,
        started_at=row.started_at,
        completed_at=row.completed_at,
    )
