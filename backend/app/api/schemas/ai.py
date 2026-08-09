"""Request/response schemas for the isolated AI Module HTTP endpoints.

These Pydantic models are the wire contract for the four capability endpoints
exposed by :mod:`app.api.routers.ai` (``/ai/intent``, ``/ai/hints``,
``/ai/evaluate``, ``/ai/evaluate-explanation``). They translate the AI Module's
internal carriers (frozen dataclasses like :class:`~app.ai_module.intent.IntentResult`
and :class:`~app.ai_module.hint_generation.HintGenerationResult`) into JSON-safe
transport shapes, and back the other way for request bodies.

They live apart from :mod:`app.domain.dto` on purpose: the AI Module is meant to
be separable (it could later run as its own FastAPI app), so its transport shapes
are kept isolated from the core domain DTOs.

Each response model provides a ``from_result`` classmethod that maps the
corresponding AI Module dataclass onto the wire shape, keeping the router thin.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.ai_module.explanation_eval import ExplanationEvaluation
from app.ai_module.hint_generation import HintGenerationResult
from app.ai_module.intent import IntentResult
from app.ai_module.open_ended_eval import OpenEndedEvaluation
from app.ai_module.intent import Intent
from app.ai_module.safety import SafetyCategory
from app.domain.constants import MAX_CHILD_AGE, MIN_CHILD_AGE
from app.domain.enums import (
    AttemptEvaluation,
    EvaluationSource,
    HintLevel,
    ProblemKind,
)
from app.domain.models.problem import HintTemplate, Problem

__all__ = [
    "IntentRequest",
    "SafetyVerdict",
    "IntentResponse",
    "HintRequest",
    "HintResponse",
    "EvaluateRequest",
    "EvaluationOutcomePayload",
    "EvaluateResponse",
    "EvaluateExplanationRequest",
    "EvaluateExplanationResponse",
    "ProblemPayload",
]


# ---------------------------------------------------------------------------
# Shared payloads
# ---------------------------------------------------------------------------


class ProblemPayload(BaseModel):
    """The fields of a :class:`~app.domain.models.problem.Problem` needed by the
    evaluation endpoints.

    A transport-only subset that carries the grading context the AI Module needs
    (subject/topic/skill/text/canonical answer/kind). :meth:`to_problem` rebuilds
    a domain :class:`Problem` so the underlying functions can be called unchanged.
    """

    kind: ProblemKind = ProblemKind.OPEN_ENDED
    subject: str
    topic: str
    skill: str
    text: str
    canonical_answer: str
    difficulty: int = Field(default=1, ge=1)

    def to_problem(self) -> Problem:
        """Rebuild a domain :class:`Problem` from this transport payload.

        A synthetic UUID is assigned because the AI Module never persists or keys
        off the problem id — it only needs the grading context.
        """

        from uuid import uuid4

        return Problem(
            id=uuid4(),
            kind=self.kind,
            subject=self.subject,
            topic=self.topic,
            skill=self.skill,
            text=self.text,
            canonical_answer=self.canonical_answer,
            difficulty=self.difficulty,
        )


# ---------------------------------------------------------------------------
# POST /ai/intent
# ---------------------------------------------------------------------------


class IntentRequest(BaseModel):
    """Body for ``POST /ai/intent`` — the child text to classify (Req 4.1, 14.1)."""

    text: str


class SafetyVerdict(BaseModel):
    """The safety half of an intent result, surfaced for observability (Req 14.7).

    ``category`` is the harm category (or ``Safe``) and ``matched_terms`` are the
    PII-free patterns that fired — safe to log without echoing the child's text.
    """

    category: SafetyCategory
    is_safe: bool
    matched_terms: list[str] = Field(default_factory=list)


class IntentResponse(BaseModel):
    """Response for ``POST /ai/intent``: the intent kind + safety verdict (Req 4.1).

    ``requires_llm`` is ``False`` for unsafe input, and ``escalation_message`` then
    carries the predefined safe redirect — a hard signal the LLM must not be
    called (Req 4.4, 14.2).
    """

    intent: Intent
    safety: SafetyVerdict
    requires_llm: bool
    escalation_message: str | None = None

    @classmethod
    def from_result(cls, result: IntentResult) -> "IntentResponse":
        """Map an :class:`~app.ai_module.intent.IntentResult` onto the wire shape."""

        return cls(
            intent=result.intent,
            safety=SafetyVerdict(
                category=result.safety.category,
                is_safe=result.safety.is_safe,
                matched_terms=list(result.safety.matched_terms),
            ),
            requires_llm=result.requires_llm,
            escalation_message=result.escalation_message,
        )


# ---------------------------------------------------------------------------
# POST /ai/hints
# ---------------------------------------------------------------------------


class HintTemplatePayload(BaseModel):
    """A single seed-hint phrasing per level, mirroring
    :class:`~app.domain.models.problem.HintTemplate`."""

    level: HintLevel
    text: str

    def to_template(self) -> HintTemplate:
        """Rebuild the domain :class:`HintTemplate`."""

        return HintTemplate(level=self.level, text=self.text)


class HintRequest(BaseModel):
    """Body for ``POST /ai/hints`` — the hint prompt context + grading extras.

    The context fields mirror :class:`~app.learning_engine.hint_engine.prompt_context.HintPromptContext`,
    which the Hint Engine (in the Learning Engine) produces. ``canonical_answer``
    and ``hint_templates`` are passed alongside — never inside the prompt — so the
    validator can detect leakage and the fallback can substitute ground-truth
    phrasing while the prompt itself stays answer-free (Req 13.1, 13.5).
    """

    subject: str
    topic: str
    skill: str
    problem_text: str
    attempt: str | None = None
    attempt_count: int = Field(default=0, ge=0)
    hint_level: HintLevel
    age: int | None = Field(default=None, ge=MIN_CHILD_AGE, le=MAX_CHILD_AGE)
    grade: int | None = None
    canonical_answer: str
    hint_templates: list[HintTemplatePayload] = Field(default_factory=list)

    def to_prompt_context(self) -> "HintPromptContext":
        """Rebuild the Hint Engine's :class:`HintPromptContext` carrier.

        The AI Module accepts the context the Hint Engine already builds; this
        transport shape simply lets an out-of-process caller reconstruct it.
        """

        from app.learning_engine.hint_engine.prompt_context import HintPromptContext

        return HintPromptContext(
            subject=self.subject,
            topic=self.topic,
            skill=self.skill,
            problem_text=self.problem_text,
            attempt=self.attempt,
            attempt_count=self.attempt_count,
            hint_level=self.hint_level,
            age=self.age,
            grade=self.grade,
        )


class HintResponse(BaseModel):
    """Response for ``POST /ai/hints``: the phrased, validated hint (Req 13.1).

    ``source`` records whether the text came from the LLM, a deterministic
    template fallback, or the safe-escalation path; ``llm_called`` makes the
    safety-before-generation guarantee observable; ``violations`` lists any
    validation failures that triggered a fallback (PII-free — Req 14.7).
    """

    text: str
    source: str
    llm_called: bool
    violations: list[str] = Field(default_factory=list)

    @classmethod
    def from_result(cls, result: HintGenerationResult) -> "HintResponse":
        """Map a :class:`HintGenerationResult` onto the wire shape."""

        return cls(
            text=result.text,
            source=result.source.value,
            llm_called=result.llm_called,
            violations=[v.kind.value for v in result.violations],
        )


# ---------------------------------------------------------------------------
# POST /ai/evaluate  (open-ended grading)
# ---------------------------------------------------------------------------


class EvaluateRequest(BaseModel):
    """Body for ``POST /ai/evaluate`` — problem context + the child's response.

    Only open-ended reasoning is routed here; the deterministic evaluator handles
    the other kinds inside the Learning Engine (Req 7.2).
    """

    problem: ProblemPayload
    child_response: str


class EvaluationOutcomePayload(BaseModel):
    """The graded outcome the Learning Engine consumes (Req 7.2)."""

    evaluation: AttemptEvaluation
    confidence: float = Field(ge=0.0, le=1.0)
    source: EvaluationSource


class EvaluateResponse(BaseModel):
    """Response for ``POST /ai/evaluate``: the outcome + optional clarifying prompt.

    On the gentle UNCLEAR fallback path (safety block / provider failure /
    unparseable output) ``clarifying_prompt`` is populated and ``is_fallback`` is
    ``True`` (Req 16.4); on the normal graded path both are omitted.
    """

    outcome: EvaluationOutcomePayload
    clarifying_prompt: str | None = None
    is_fallback: bool = False

    @classmethod
    def from_result(cls, result: OpenEndedEvaluation) -> "EvaluateResponse":
        """Map an :class:`OpenEndedEvaluation` onto the wire shape."""

        return cls(
            outcome=EvaluationOutcomePayload(
                evaluation=result.outcome.evaluation,
                confidence=result.outcome.confidence,
                source=result.outcome.source,
            ),
            clarifying_prompt=result.clarifying_prompt,
            is_fallback=result.is_fallback,
        )


# ---------------------------------------------------------------------------
# POST /ai/evaluate-explanation
# ---------------------------------------------------------------------------


class EvaluateExplanationRequest(BaseModel):
    """Body for ``POST /ai/evaluate-explanation`` — problem + the child's explanation.

    ``expected_reasoning`` is optional; when omitted the problem's canonical answer
    is used as the grading reference (Req 8.2).
    """

    problem: ProblemPayload
    child_explanation: str
    expected_reasoning: str | None = None


class EvaluateExplanationResponse(BaseModel):
    """Response for ``POST /ai/evaluate-explanation``: understanding score + feedback.

    ``understanding_score`` is always within ``[0.0, 1.0]`` and ``feedback`` is
    always encouraging, child-safe text (Req 8.2). ``is_fallback`` marks results
    from the safe degradation path (Req 16.4).
    """

    understanding_score: float = Field(ge=0.0, le=1.0)
    feedback: str
    is_fallback: bool = False

    @classmethod
    def from_result(cls, result: ExplanationEvaluation) -> "EvaluateExplanationResponse":
        """Map an :class:`ExplanationEvaluation` onto the wire shape."""

        return cls(
            understanding_score=result.understanding_score,
            feedback=result.feedback,
            is_fallback=result.is_fallback,
        )
