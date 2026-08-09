"""Explanation evaluation — grading a child's "explain your answer" step.

After a child answers correctly, ThinkMate asks them to explain their reasoning
(Req 8.1). The AI Module evaluates that explanation against the expected
reasoning and returns an *understanding score* plus *encouraging feedback*
(Req 8.2); the Learning Service then records an explanation-success outcome and
presents the feedback with a "try another" offer (Req 8.3, 8.4).

This module owns the AI side of that flow. Like every generation path it is
safety-first: the Safety Filter runs on the child's explanation before any LLM
call (Req 14.1, 14.2). Parsing of the model output is isolated and defensive, and
on *any* failure — safety block, provider error/timeout, or unparseable output —
it returns a safe, low-confidence result with gentle encouraging feedback rather
than blocking the child (Req 16.4).

The public surface is the :class:`ExplanationEvaluation` result type (a small
carrier of ``understanding_score`` + ``feedback``) and the :func:`evaluate_explanation`
function. Everything runs offline with the deterministic ``StubLlmProvider``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from app.ai_module.llm.provider import LlmProvider, StructuredPrompt
from app.ai_module.safety import safety_filter
from app.domain.models.problem import Problem

__all__ = [
    "ExplanationEvaluation",
    "evaluate_explanation",
]


# The understanding score / feedback used when we cannot obtain a real judgement
# (safety block, provider failure, or unparseable output). Low but non-zero-tone:
# we never shame the child, and a failed grade is not the child's fault (Req 15.1).
_SAFE_FALLBACK_SCORE: float = 0.0
_SAFE_FALLBACK_FEEDBACK: str = (
    "Thanks for sharing your thinking! I couldn't quite follow all of it this "
    "time — want to try explaining it once more?"
)

# Generic warm encouragement used when the model returns a score but no feedback.
_DEFAULT_ENCOURAGEMENT: str = "Nice work explaining your thinking — keep it up!"

_EXPLANATION_SYSTEM_RULES: tuple[str, ...] = (
    "You are evaluating how well a child understands their own correct answer, "
    "for educational use only.",
    "Be warm and encouraging; never shame the child for an unclear explanation.",
    "Respond with a compact JSON object: "
    '{"understanding_score": <0.0-1.0>, "feedback": <short encouraging string>}.',
)


@dataclass(frozen=True)
class ExplanationEvaluation:
    """Result of evaluating a child's explanation.

    ``understanding_score`` is always within ``[0.0, 1.0]`` (Req 8.2) and
    ``feedback`` is always a non-empty, encouraging string suitable to show a
    child. ``is_fallback`` marks results produced by the safe degradation path so
    callers can distinguish a real judgement from a graceful default.
    """

    understanding_score: float
    feedback: str
    is_fallback: bool = False


def _safe_fallback() -> ExplanationEvaluation:
    """Return the safe, low-confidence result used on any failure path."""

    return ExplanationEvaluation(
        understanding_score=_SAFE_FALLBACK_SCORE,
        feedback=_SAFE_FALLBACK_FEEDBACK,
        is_fallback=True,
    )


def _build_prompt(
    problem: Problem,
    expected_reasoning: str,
    child_explanation: str,
) -> StructuredPrompt:
    """Assemble the provider-neutral prompt for grading an explanation."""

    text = (
        f"Subject: {problem.subject} | Topic: {problem.topic} | Skill: {problem.skill}\n"
        f"Problem: {problem.text}\n"
        f"Expected reasoning (for grading only): {expected_reasoning}\n"
        f"Child's explanation: {child_explanation}\n"
        "Score how well the child understands their reasoning and reply with the "
        "JSON object described above."
    )
    return StructuredPrompt(
        text=text,
        hint_level=None,
        system_rules=_EXPLANATION_SYSTEM_RULES,
        metadata={"subject": problem.subject, "topic": problem.topic},
    )


def _clamp_score(value: object) -> float | None:
    """Coerce ``value`` to a score in ``[0.0, 1.0]``; ``None`` if not numeric."""

    if isinstance(value, bool):  # bool is an int subclass; reject it explicitly.
        return None
    if not isinstance(value, (int, float)):
        return None
    return max(0.0, min(1.0, float(value)))


def _parse_completion(raw: str) -> ExplanationEvaluation | None:
    """Defensively parse a model completion into an :class:`ExplanationEvaluation`.

    Accepts a compact JSON object of the form
    ``{"understanding_score": 0.7, "feedback": "..."}``. If ``raw`` is not a JSON
    object, or the score is missing / out of range, this returns ``None`` so the
    caller can fall back to the safe result. A missing/blank ``feedback`` is
    tolerated by substituting generic warm encouragement.
    """

    if not raw or not raw.strip():
        return None

    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        return None

    if not isinstance(parsed, dict):
        return None

    score = _clamp_score(parsed.get("understanding_score"))
    if score is None:
        return None

    raw_feedback = parsed.get("feedback")
    feedback = raw_feedback.strip() if isinstance(raw_feedback, str) else ""
    if not feedback:
        feedback = _DEFAULT_ENCOURAGEMENT

    return ExplanationEvaluation(understanding_score=score, feedback=feedback)


def evaluate_explanation(
    problem: Problem,
    child_explanation: str,
    *,
    provider: LlmProvider,
    expected_reasoning: str | None = None,
) -> ExplanationEvaluation:
    """Evaluate a child's ``child_explanation`` and return score + feedback.

    Safety-first and failure-tolerant:

    1. **Safety Filter** runs before any generation; flagged input returns the
       safe fallback and never reaches the provider (Req 14.1, 14.2).
    2. The explanation is graded by the injected ``provider`` behind the
       provider-agnostic boundary (Req 16.1).
    3. Provider errors/timeouts and unparseable/invalid output both degrade to a
       safe, low-confidence result with gentle feedback (Req 16.4).
    4. A valid completion yields an understanding score in ``[0.0, 1.0]`` plus
       encouraging feedback (Req 8.2).

    Parameters
    ----------
    problem:
        The problem whose explanation is being graded (provides context).
    child_explanation:
        The child's raw explanation of their reasoning.
    provider:
        Any object satisfying :class:`~app.ai_module.llm.provider.LlmProvider`.
    expected_reasoning:
        Optional expected-reasoning text for grading. Defaults to the problem's
        canonical answer when not supplied.

    Returns
    -------
    ExplanationEvaluation
        The graded score + feedback, or the safe fallback on any failure.
    """

    # 1. Safety before generation.
    if safety_filter(child_explanation).is_unsafe:
        return _safe_fallback()

    reasoning = expected_reasoning if expected_reasoning is not None else problem.canonical_answer

    # 2. Generate behind the provider-agnostic boundary.
    prompt = _build_prompt(problem, reasoning, child_explanation)
    try:
        raw = provider.complete(prompt)
    except Exception:
        return _safe_fallback()

    # 3. Parse + validate defensively.
    result = _parse_completion(raw)
    if result is None:
        return _safe_fallback()

    return result
