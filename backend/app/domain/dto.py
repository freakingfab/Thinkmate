"""API-facing request/response data carriers (DTOs).

These are the transport-layer shapes accepted and returned by the User Service
and Learning Service (see the Protocol signatures in the design's "Components and
Interfaces"). They are intentionally separate from the core domain models in
``app.domain.models`` so the persisted/domain shape can evolve independently of
the wire contract.

Field validation mirrors the domain rules where a request maps onto a domain
model — e.g. :class:`CreateChildProfileRequest` enforces the same age window
(Req 2.2) and subject allowlist (Req 2.3) as :class:`ChildProfile` so invalid
input is rejected at the boundary.
"""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.domain.constants import ALLOWED_SUBJECTS, MAX_CHILD_AGE, MIN_CHILD_AGE
from app.domain.enums import (
    AttemptEvaluation,
    ExploreKind,
    HintLevel,
    LearningMode,
    SessionResult,
)

# ---------------------------------------------------------------------------
# User Service requests
# ---------------------------------------------------------------------------


class RegisterParentRequest(BaseModel):
    """Payload to register a new parent account (Req 1.1).

    Only an email and a plaintext password are accepted; the password is hashed
    by the User Service and never stored or echoed in plaintext (Req 1.5).
    """

    email: str
    password: str


class CreateChildProfileRequest(BaseModel):
    """Payload to create a child profile under an authenticated parent (Req 2.1).

    Carries only the minimal, non-PII fields ThinkMate stores for a child
    (Req 2.4) and enforces the same age/subject rules as ``ChildProfile``.
    """

    nickname: str
    age: int = Field(ge=MIN_CHILD_AGE, le=MAX_CHILD_AGE)  # 8..12 inclusive (Req 2.2)
    grade: int
    preferred_subjects: list[str] = Field(default_factory=list)

    @field_validator("preferred_subjects")
    @classmethod
    def subjects_must_be_allowed(cls, v: list[str]) -> list[str]:
        """Reject any subject outside {Mathematics, Science, Logic} (Req 2.3)."""
        if not set(v).issubset(ALLOWED_SUBJECTS):
            allowed = ", ".join(sorted(ALLOWED_SUBJECTS))
            raise ValueError(f"preferred_subjects must be a subset of {{{allowed}}}")
        return v


# ---------------------------------------------------------------------------
# Learning Service requests
# ---------------------------------------------------------------------------


class StartSessionRequest(BaseModel):
    """Payload to start a Solve / Explore / Challenge session (Req 3.1, 5.1)."""

    child_id: UUID
    mode: LearningMode
    subject: str
    topic: str
    skill: str


class ExploreChildContext(BaseModel):
    """Non-PII child context passed alongside an Explore question.

    Explore prompts are age-appropriate, so a small, optional slice of the
    child's profile (age, grade, and the subject/topic in view) is carried here.
    It never includes PII — only the minimal fields ThinkMate already stores for
    a child (Req 2.4).
    """

    age: int | None = Field(default=None, ge=MIN_CHILD_AGE, le=MAX_CHILD_AGE)
    grade: int | None = None
    subject: str | None = None
    topic: str | None = None


class ExploreRequest(BaseModel):
    """Payload for an Explore-mode question the child asks (Req 4.1)."""

    question: str
    child_context: ExploreChildContext | None = None


# ---------------------------------------------------------------------------
# Learning Service responses
# ---------------------------------------------------------------------------


class HintPayload(BaseModel):
    """The hint served after a non-correct attempt: which level, and its text.

    Referenced as ``result.hint.level`` / ``result.hint.text`` by callers (see
    the design's usage example and the submit-attempt API response shape).
    """

    level: HintLevel
    text: str


class AttemptResult(BaseModel):
    """Result of submitting an attempt (Req 3.2, 3.4).

    On a correct attempt ``solved`` is ``True`` and ``hint`` is ``None`` (the
    child is celebrated and asked to explain — Exception_1). Otherwise ``hint``
    carries the progressively-selected assistance for the child.
    """

    evaluation: AttemptEvaluation
    solved: bool = False
    attempt_number: int = Field(ge=1)
    session_result: SessionResult = SessionResult.IN_PROGRESS
    hint: HintPayload | None = None


class ExplanationResult(BaseModel):
    """Result of evaluating a child's explanation of their reasoning (Req 8.2).

    Carries the AI Module's understanding score plus encouraging feedback, and a
    flag offering another problem (Req 8.4).
    """

    understanding_score: float = Field(ge=0.0, le=1.0)
    feedback: str
    can_try_another: bool = True


class ExploreResponse(BaseModel):
    """Result of an Explore-mode question (Req 4.2, 4.3, 4.4).

    ``kind`` records which branch the AI Module took:

    * :attr:`~app.domain.enums.ExploreKind.GUIDING_QUESTION` — a guiding question
      that never reveals the answer (learnable concept, Req 4.2).
    * :attr:`~app.domain.enums.ExploreKind.FACTUAL_ANSWER` — a factual answer with
      added context (factual curiosity / Exception_3, Req 4.3).
    * :attr:`~app.domain.enums.ExploreKind.SAFE_ESCALATION` — the predefined safe
      escalation message for an unsafe question, produced with no LLM call
      (Req 4.4).

    ``text`` is the child-facing message. ``llm_called`` makes the
    safety-before-generation guarantee observable — it is ``False`` on the safe
    escalation path (Req 4.4) and ``True`` for the two generated branches.
    """

    kind: ExploreKind
    text: str
    llm_called: bool


__all__ = [
    "RegisterParentRequest",
    "CreateChildProfileRequest",
    "StartSessionRequest",
    "ExploreChildContext",
    "ExploreRequest",
    "HintPayload",
    "AttemptResult",
    "ExplanationResult",
    "ExploreResponse",
]
