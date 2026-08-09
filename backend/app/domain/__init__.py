"""Shared domain vocabulary for ThinkMate.

This package is the neutral, behavior-free core that both the Learning Engine and
the AI Module depend on (never the reverse), which avoids a circular dependency
between the two top-level packages. It exposes:

* **Enums** (:mod:`app.domain.enums`) — the shared vocabulary.
* **Models** (:mod:`app.domain.models`) — persisted / API-facing Pydantic models,
  split by aggregate (child, problem, attempt, session).
* **Value objects** (:mod:`app.domain.value_objects`) — frozen dataclasses used
  internally by the deterministic engine (hint selection state, evaluation
  outcome).
* **DTOs** (:mod:`app.domain.dto`) — API request/response carriers.
"""

from app.domain.constants import ALLOWED_SUBJECTS, MAX_CHILD_AGE, MIN_CHILD_AGE
from app.domain.dto import (
    AttemptResult,
    CreateChildProfileRequest,
    ExplanationResult,
    HintPayload,
    RegisterParentRequest,
    StartSessionRequest,
)
from app.domain.enums import (
    AttemptEvaluation,
    EvaluationSource,
    HintLevel,
    LearningMode,
    ProblemKind,
    SessionResult,
)
from app.domain.models import (
    Attempt,
    ChildProfile,
    HintTemplate,
    LearningSession,
    Problem,
)
from app.domain.value_objects import EvaluationOutcome, HintSelectionState

__all__ = [
    # enums
    "HintLevel",
    "LearningMode",
    "SessionResult",
    "AttemptEvaluation",
    "ProblemKind",
    "EvaluationSource",
    # constants
    "ALLOWED_SUBJECTS",
    "MIN_CHILD_AGE",
    "MAX_CHILD_AGE",
    # models
    "ChildProfile",
    "Problem",
    "HintTemplate",
    "Attempt",
    "LearningSession",
    # value objects
    "HintSelectionState",
    "EvaluationOutcome",
    # dtos
    "RegisterParentRequest",
    "CreateChildProfileRequest",
    "StartSessionRequest",
    "HintPayload",
    "AttemptResult",
    "ExplanationResult",
]
