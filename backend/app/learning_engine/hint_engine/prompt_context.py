"""Structured prompt context handed from the Hint Engine to the AI Module.

The Hint Engine owns *strategy* (which :class:`HintLevel` to serve); the AI
Module owns *language* (phrasing that level for a child). :class:`HintPromptContext`
is the deterministic, immutable hand-off between the two: it carries everything
the AI Module needs to phrase a hint, plus the guardrail that keeps the final
answer hidden below H4 (design "AI Orchestration Pipeline", Req 13.1).

It is a frozen dataclass — not a Pydantic/transport model — because it is an
internal carrier produced by the deterministic core, mirroring the sibling
value objects in :mod:`app.domain.value_objects`.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.enums import HintLevel

# Default pedagogical objective attached to every hint prompt: the AI Module
# nudges the child toward the next step, it never hands over the solution.
DEFAULT_OBJECTIVE = "Help the child discover the next step"

# Guardrail phrasing injected for every level *below* H4 (Req 13.1): the phrased
# hint must not contain the problem's canonical answer. At H4 the system is
# explicitly solving the problem *together* with the child, so the rule relaxes.
NO_ANSWER_RULE = "Do not reveal the final answer"
RELAXED_RULE = ""

__all__ = ["HintPromptContext", "DEFAULT_OBJECTIVE", "NO_ANSWER_RULE", "RELAXED_RULE"]


@dataclass(frozen=True)
class HintPromptContext:
    """Immutable, structured context the AI Module phrases into a child-facing hint.

    Attributes:
        age: Child age (8-12) when known, else ``None``. Sourced from the child
            profile, which the :class:`LearningSession` does not itself carry, so
            it is populated only when a profile is supplied to the builder.
        grade: Child grade level when known, else ``None`` (same sourcing as age).
        subject: The session subject (e.g. "Mathematics").
        topic: The session topic.
        skill: The specific skill being practiced.
        problem_text: The problem statement the child is working on.
        attempt: The child's most recent response, or ``None`` if none yet.
        attempt_count: Number of attempts made so far in the session.
        hint_level: The strategy level selected by the Hint Engine (H0-H4).
        objective: The pedagogical goal for the AI Module (defaults to
            :data:`DEFAULT_OBJECTIVE`).
        rule: The answer-disclosure guardrail — :data:`NO_ANSWER_RULE` for levels
            below H4, :data:`RELAXED_RULE` at H4.
    """

    subject: str
    topic: str
    skill: str
    problem_text: str
    attempt: str | None
    attempt_count: int
    hint_level: HintLevel
    age: int | None = None
    grade: int | None = None
    objective: str = DEFAULT_OBJECTIVE
    rule: str = NO_ANSWER_RULE
