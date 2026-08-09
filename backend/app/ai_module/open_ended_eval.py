"""Open-ended response evaluation — the LLM-routed grading path of the AI Module.

The Evaluation Orchestrator grades math / multiple-choice / structured problems
deterministically; only *open-ended reasoning* falls through to the AI Module
(Req 7.2). This module owns that path. It:

1. Runs the Safety Filter on the child's response *before* any generation call,
   so unsafe text never reaches the ``LlmProvider`` (Req 14.1, 14.2).
2. Builds a provider-neutral :class:`StructuredPrompt` and asks the injected
   ``LlmProvider`` to grade the response.
3. Parses the model output *defensively* into an :class:`EvaluationOutcome`
   sourced from :attr:`EvaluationSource.LLM`, carrying the model's confidence
   (Req 7.2).
4. On *any* failure — safety block, provider error/timeout, or unparseable /
   invalid output — degrades gracefully to ``UNCLEAR`` paired with the gentle
   clarifying prompt, matching the "AI module unavailable" fallback (Req 16.4).

The public surface is small: the pure :func:`evaluate_open_ended` function and
:class:`AiOpenEndedEvaluator`, a concrete class that conforms structurally to the
Learning Engine's :class:`~app.learning_engine.evaluation.ports.OpenEndedEvaluator`
port so it can be injected straight into the Evaluation Orchestrator (task 4.2).

Everything runs with the deterministic :class:`StubLlmProvider` and no external
services, so local runs and tests are fully offline.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from app.ai_module.fallbacks import unclear_open_ended_fallback
from app.ai_module.llm.provider import LlmProvider, StructuredPrompt
from app.ai_module.safety import safety_filter
from app.domain.enums import AttemptEvaluation, EvaluationSource
from app.domain.models.problem import Problem
from app.domain.value_objects import EvaluationOutcome

__all__ = [
    "OpenEndedEvaluation",
    "evaluate_open_ended",
    "AiOpenEndedEvaluator",
]


# The grading behaviour an open-ended evaluation may legitimately return. Note
# CORRECT / PARTIALLY_CORRECT / INCORRECT / UNCLEAR are all valid model verdicts;
# NO_ATTEMPT is handled deterministically upstream by the orchestrator, so we do
# not expect it here (but we still accept it defensively if the model emits it).
_EVALUATION_BY_VALUE: dict[str, AttemptEvaluation] = {
    member.value.upper(): member for member in AttemptEvaluation
}

# System guardrails carried on the prompt: educational-only scope, and an explicit
# instruction that grading an explanation must never coach the child toward the
# answer. Kept as data so they are inspectable/testable.
_OPEN_ENDED_SYSTEM_RULES: tuple[str, ...] = (
    "You are grading a child's open-ended reasoning for educational use only.",
    "Judge the response; do not reveal or restate the final answer.",
    "Respond with a compact JSON object: "
    '{"evaluation": <CORRECT|PARTIALLY_CORRECT|INCORRECT|UNCLEAR>, '
    '"confidence": <0.0-1.0>}.',
)


@dataclass(frozen=True)
class OpenEndedEvaluation:
    """The full result of an open-ended evaluation.

    Carries the :class:`EvaluationOutcome` the Learning Engine consumes, plus an
    optional ``clarifying_prompt``. The prompt is populated *only* on the fallback
    path (safety block / provider failure / unparseable output), where the outcome
    is ``UNCLEAR`` and the child should be gently invited to say a bit more
    (Req 16.4). On the normal graded path ``clarifying_prompt`` is ``None``.
    """

    outcome: EvaluationOutcome
    clarifying_prompt: str | None = None

    @property
    def is_fallback(self) -> bool:
        """``True`` when this result came from the gentle UNCLEAR fallback path."""

        return self.clarifying_prompt is not None


def _unclear_fallback() -> OpenEndedEvaluation:
    """Build the deterministic UNCLEAR result with the gentle clarifying prompt.

    Confidence is ``0.0`` because no model actually assessed the response; the
    source is still ``LLM`` because the attempt was routed down the open-ended
    (non-deterministic) path.
    """

    return OpenEndedEvaluation(
        outcome=EvaluationOutcome(
            evaluation=AttemptEvaluation.UNCLEAR,
            confidence=0.0,
            source=EvaluationSource.LLM,
        ),
        clarifying_prompt=unclear_open_ended_fallback(),
    )


def _build_prompt(problem: Problem, child_response: str) -> StructuredPrompt:
    """Assemble the provider-neutral grading prompt for an open-ended response.

    Unlike a *hint* prompt, an evaluation prompt legitimately needs the expected
    answer as grading context, so it is included in the assembled ``text``. It is
    deliberately kept out of ``metadata`` (which must stay answer-free), and the
    system rules forbid the model from restating it back to the child.
    """

    text = (
        f"Subject: {problem.subject} | Topic: {problem.topic} | Skill: {problem.skill}\n"
        f"Problem: {problem.text}\n"
        f"Expected reasoning / answer (for grading only): {problem.canonical_answer}\n"
        f"Child's response: {child_response}\n"
        "Grade the child's reasoning and reply with the JSON object described above."
    )
    return StructuredPrompt(
        text=text,
        hint_level=None,
        system_rules=_OPEN_ENDED_SYSTEM_RULES,
        metadata={"subject": problem.subject, "topic": problem.topic},
    )


def _clamp_confidence(value: object) -> float | None:
    """Coerce ``value`` to a confidence in ``[0.0, 1.0]``; ``None`` if not numeric."""

    if isinstance(value, bool):  # bool is an int subclass; reject it explicitly.
        return None
    if not isinstance(value, (int, float)):
        return None
    return max(0.0, min(1.0, float(value)))


def _parse_completion(raw: str) -> EvaluationOutcome | None:
    """Defensively parse a model completion into an :class:`EvaluationOutcome`.

    Accepts a compact JSON object of the form
    ``{"evaluation": "CORRECT", "confidence": 0.82}``. Parsing is intentionally
    tolerant of surrounding whitespace and case, but strict about validity:

    * If ``raw`` is not a JSON object, or lacks a recognisable ``evaluation`` key,
      or the ``confidence`` is missing/out of range, this returns ``None`` so the
      caller can fall back to the gentle UNCLEAR path.

    Returning ``None`` (rather than raising) keeps the failure handling in one
    place in :func:`evaluate_open_ended`.
    """

    if not raw or not raw.strip():
        return None

    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        return None

    if not isinstance(parsed, dict):
        return None

    raw_evaluation = parsed.get("evaluation")
    if not isinstance(raw_evaluation, str):
        return None

    evaluation = _EVALUATION_BY_VALUE.get(raw_evaluation.strip().upper())
    if evaluation is None:
        return None

    confidence = _clamp_confidence(parsed.get("confidence"))
    if confidence is None:
        return None

    return EvaluationOutcome(
        evaluation=evaluation,
        confidence=confidence,
        source=EvaluationSource.LLM,
    )


def evaluate_open_ended(
    problem: Problem,
    child_response: str,
    *,
    provider: LlmProvider,
) -> OpenEndedEvaluation:
    """Grade an open-ended ``child_response`` against ``problem`` via the LLM.

    The pipeline is safety-first and failure-tolerant:

    1. **Safety Filter** runs before any generation. Flagged input is *not* sent
       to the provider; it returns the gentle UNCLEAR fallback instead (Req 14.1,
       14.2).
    2. The response is graded by the injected ``provider`` behind the
       provider-agnostic boundary (Req 16.1).
    3. Provider errors/timeouts and unparseable/invalid output both degrade to the
       UNCLEAR fallback with the clarifying prompt (Req 16.4).
    4. A valid completion yields an :class:`EvaluationOutcome` sourced from the
       LLM with the model's confidence (Req 7.2).

    Parameters
    ----------
    problem:
        The open-ended problem being attempted (provides grading context).
    child_response:
        The child's raw reasoning to grade.
    provider:
        Any object satisfying :class:`~app.ai_module.llm.provider.LlmProvider`.

    Returns
    -------
    OpenEndedEvaluation
        The graded outcome, or the gentle UNCLEAR fallback on any failure.
    """

    # 1. Safety before generation — never send flagged text to the provider.
    if safety_filter(child_response).is_unsafe:
        return _unclear_fallback()

    # 2. Generate behind the provider-agnostic boundary.
    prompt = _build_prompt(problem, child_response)
    try:
        raw = provider.complete(prompt)
    except Exception:
        # Any provider error/timeout -> deterministic gentle fallback (Req 16.4).
        return _unclear_fallback()

    # 3. Parse + validate defensively.
    outcome = _parse_completion(raw)
    if outcome is None:
        return _unclear_fallback()

    return OpenEndedEvaluation(outcome=outcome, clarifying_prompt=None)


class AiOpenEndedEvaluator:
    """AI-backed open-ended evaluator conforming to the Learning Engine port.

    Structurally satisfies
    :class:`~app.learning_engine.evaluation.ports.OpenEndedEvaluator` (an async
    ``evaluate(problem, child_response) -> EvaluationOutcome``), so it can be
    injected into the Evaluation Orchestrator in place of the deterministic
    ``UnclearOpenEndedEvaluator`` default. It holds the injected ``LlmProvider``
    and delegates the real work to :func:`evaluate_open_ended`.

    The gentle clarifying prompt produced on the fallback path is exposed via
    :attr:`last_clarifying_prompt` for callers (e.g. the Learning Service) that
    want to surface it to the child, since the port's return type is only an
    :class:`EvaluationOutcome`.
    """

    def __init__(self, provider: LlmProvider) -> None:
        self._provider = provider
        self.last_clarifying_prompt: str | None = None

    async def evaluate(self, problem: Problem, child_response: str) -> EvaluationOutcome:
        """Evaluate ``child_response`` and return its :class:`EvaluationOutcome`.

        The grading itself is synchronous and CPU-cheap (no real I/O with the
        stub), so this simply awaits nothing and returns the outcome; the ``async``
        signature exists to satisfy the port so a real async provider can slot in
        later. The clarifying prompt (if any) is recorded on
        :attr:`last_clarifying_prompt`.
        """

        result = evaluate_open_ended(problem, child_response, provider=self._provider)
        self.last_clarifying_prompt = result.clarifying_prompt
        return result.outcome
