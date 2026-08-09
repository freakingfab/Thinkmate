"""Ports (abstractions) the Evaluation Orchestrator depends on.

The orchestrator's job is to *route*: deterministic problems go to the
deterministic evaluator, and open-ended reasoning is delegated elsewhere. To
keep the deterministic Learning Engine independent of the AI Module (design
principle 4, "LLM is replaceable"; Req 16.2), the orchestrator depends on the
:class:`OpenEndedEvaluator` abstraction defined here rather than on any concrete
AI implementation.

The concrete AI-backed evaluator is wired later (task 9.5). Until then — and
whenever the AI Module is unreachable — :class:`UnclearOpenEndedEvaluator`
provides a deterministic default that grades open-ended responses as ``UNCLEAR``
with a gentle clarifying prompt, matching the design's "AI module unavailable"
fallback (Req 16.4). This keeps the orchestrator fully functional standalone.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from app.ai_module.fallbacks import unclear_open_ended_fallback
from app.domain.enums import AttemptEvaluation, EvaluationSource
from app.domain.models.problem import Problem
from app.domain.value_objects import EvaluationOutcome

__all__ = [
    "OpenEndedEvaluator",
    "UnclearOpenEndedEvaluator",
]


@runtime_checkable
class OpenEndedEvaluator(Protocol):
    """Structural interface for grading open-ended (LLM-routed) responses.

    This is the seam between the deterministic orchestrator and the AI Module.
    Implementations return an :class:`EvaluationOutcome` sourced from
    :attr:`EvaluationSource.LLM` carrying the model's confidence. The orchestrator
    depends only on this Protocol, never on a concrete AI implementation, so the
    underlying model can be swapped without touching learning strategy.
    """

    async def evaluate(self, problem: Problem, child_response: str) -> EvaluationOutcome:
        """Evaluate an open-ended ``child_response`` against ``problem``."""
        ...


class UnclearOpenEndedEvaluator:
    """Deterministic default open-ended evaluator: always ``UNCLEAR``.

    Used as the standalone default before the AI Module is wired (task 9.5) and
    as the graceful fallback when the AI Module/LLM is unreachable or times out
    (Req 16.4). It never calls an LLM; it returns ``UNCLEAR`` paired with the
    gentle clarifying prompt so the child is invited to say a bit more.

    The clarifying prompt itself is surfaced to the child by the Learning Service
    layer; this evaluator's contract is only to classify the outcome, so the
    prompt is exposed via :attr:`clarifying_prompt` for callers that need it.
    """

    def __init__(self) -> None:
        self.clarifying_prompt: str = unclear_open_ended_fallback()

    async def evaluate(self, problem: Problem, child_response: str) -> EvaluationOutcome:
        """Return an ``UNCLEAR`` outcome from the LLM source with zero confidence.

        Confidence is ``0.0`` because no model actually assessed the response —
        this is a fallback, not a graded judgement. ``source`` is ``LLM`` because
        the response was routed down the open-ended (non-deterministic) path.
        """

        return EvaluationOutcome(
            evaluation=AttemptEvaluation.UNCLEAR,
            confidence=0.0,
            source=EvaluationSource.LLM,
        )
