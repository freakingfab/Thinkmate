"""Deterministic Hint Engine — selects assistance *strategy*, never language.

This is the most important backend component: it decides *which* progressive
hint level (H0-H4) to serve from immutable session state, and it hands the AI
Module a structured context to phrase that level. It never calls an LLM and owns
no natural language.

The selection algorithm (design "Hint Selection Algorithm") guarantees:

* **Monotonic, bounded escalation** — the returned level is never lower than the
  session's ``current_level`` and never exceeds H4 (``max(proposed, current)``).
* **Exception_2 short-circuit** — three or more consecutive failures jump
  straight to H4 "let's solve this together".
* **Caller contract** — the routine is never invoked for a CORRECT attempt
  (Exception_1 is handled by the caller, which celebrates instead). This is
  asserted defensively.

``select_hint_level`` is a *pure* function of its :class:`HintSelectionState`
input; keeping the state frozen guarantees the decision is reproducible.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from app.domain.enums import AttemptEvaluation, HintLevel
from app.domain.value_objects import HintSelectionState

from .prompt_context import NO_ANSWER_RULE, RELAXED_RULE, HintPromptContext

if TYPE_CHECKING:
    from app.domain.models.child import ChildProfile
    from app.domain.models.session import LearningSession

__all__ = ["HintEngine"]

# Exception_2 threshold: at or above this many successive non-correct attempts,
# the engine escalates directly to a guided solution (Req 6.4).
CONSECUTIVE_FAILURE_ESCALATION_THRESHOLD = 3

# Standard progressive escalation keyed on attempt count (design algorithm).
# attempt_count -> proposed level; any count beyond the table maps to H4.
_ATTEMPT_COUNT_TO_LEVEL: dict[int, HintLevel] = {
    0: HintLevel.H0_ENCOURAGE,
    1: HintLevel.H1_RECALL,
    2: HintLevel.H2_CONCEPT,
    3: HintLevel.H3_CONCRETE_STEP,
}


class HintEngine:
    """Concrete deterministic hint engine (implements ``HintEngineProtocol``)."""

    def select_hint_level(self, state: HintSelectionState) -> HintLevel:
        """Select the assistance level for a non-correct attempt.

        Pure function of ``state``. Enforces the design's postconditions:
        result is in H0..H4 and never below ``state.current_level``.

        Args:
            state: Immutable snapshot of the session (current level, attempt
                count, consecutive failures, last evaluation).

        Returns:
            The selected :class:`HintLevel`, monotonically non-regressing.

        Raises:
            AssertionError: If called for a CORRECT evaluation (Exception_1 is
                the caller's responsibility — Req 6.6/13.2).
        """
        # Caller contract: correctness is celebrated by the caller, so this
        # routine must never be reached for a CORRECT attempt (Exception_1).
        assert (
            state.last_evaluation != AttemptEvaluation.CORRECT
        ), "select_hint_level must not be called for a CORRECT attempt (Exception_1)"

        # Exception_2: repeated struggle -> jump to guided solution (Req 6.4).
        if state.consecutive_failures >= CONSECUTIVE_FAILURE_ESCALATION_THRESHOLD:
            return HintLevel.H4_GUIDED_SOLUTION

        # Standard progressive escalation keyed on attempt count; anything past
        # the explicit table falls to the guided solution.
        proposed = _ATTEMPT_COUNT_TO_LEVEL.get(
            state.attempt_count, HintLevel.H4_GUIDED_SOLUTION
        )

        # Enforce monotonic escalation: never step backward (Req 6.2). Because
        # HintLevel is an IntEnum, max also bounds the result at H4 (Req 6.3).
        return max(proposed, state.current_level)

    def build_hint_prompt_context(
        self,
        session: "LearningSession",
        level: HintLevel,
        child: Optional["ChildProfile"] = None,
    ) -> HintPromptContext:
        """Build the structured context the AI Module phrases into a hint.

        The context carries the child/problem framing plus the guardrail that
        keeps the canonical answer hidden below H4 (Req 13.1). Age and grade live
        on the child profile — which the session does not itself carry — so they
        are populated only when a matching ``child`` profile is supplied.

        Args:
            session: The in-flight learning session.
            level: The strategy level chosen by :meth:`select_hint_level`.
            child: Optional child profile used to enrich age/grade personalization.

        Returns:
            A frozen :class:`HintPromptContext` for the AI Module.
        """
        last_attempt = session.attempts[-1].child_response if session.attempts else None

        # Below H4 the phrased hint must never leak the answer; at H4 the system
        # is explicitly solving the problem together with the child (Req 13.1/13.3).
        rule = NO_ANSWER_RULE if level < HintLevel.H4_GUIDED_SOLUTION else RELAXED_RULE

        return HintPromptContext(
            age=child.age if child is not None else None,
            grade=child.grade if child is not None else None,
            subject=session.subject,
            topic=session.topic,
            skill=session.skill,
            problem_text=session.problem.text,
            attempt=last_attempt,
            attempt_count=len(session.attempts),
            hint_level=level,
            rule=rule,
        )
