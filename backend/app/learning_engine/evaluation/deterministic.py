"""Deterministic answer evaluation.

This is the cheap, certain path of the Evaluation Orchestrator. It grades
``MathNumeric``, ``MultipleChoice``, and ``Structured`` problems entirely in
pure Python — no LLM call — and always reports ``confidence == 1.0``. Only
``OpenEnded`` problems fall through to the AI Module, so :meth:`can_evaluate`
returns ``False`` for them.

The algorithm follows the design's ``deterministic_evaluate`` exactly:

    normalize -> detect no-attempt -> match on ProblemKind

Parsing/normalization helpers live in sibling modules (:mod:`no_attempt`,
:mod:`parsing`) so this file stays focused on the grading decision. The
:class:`DeterministicEvaluator` Protocol is the seam the Evaluation Orchestrator
(task 4.2) depends on; :class:`RuleBasedDeterministicEvaluator` is the concrete
implementation.
"""

from __future__ import annotations

from typing import Callable, Protocol, runtime_checkable

from app.domain.enums import AttemptEvaluation, EvaluationSource, ProblemKind
from app.domain.models.problem import Problem
from app.domain.value_objects import EvaluationOutcome

from app.learning_engine.evaluation.no_attempt import (
    is_empty,
    matches_no_attempt_phrase,
    normalize,
)
from app.learning_engine.evaluation.parsing import extract_choice_label, parse_number

__all__ = [
    "DeterministicEvaluator",
    "RuleBasedDeterministicEvaluator",
    "StructuredRule",
]

# Kinds this evaluator can grade without any LLM involvement.
_DETERMINISTIC_KINDS = frozenset(
    {ProblemKind.MATH_NUMERIC, ProblemKind.MULTIPLE_CHOICE, ProblemKind.STRUCTURED}
)

# All deterministic outcomes carry perfect confidence by contract.
_DETERMINISTIC_CONFIDENCE = 1.0

# A Structured rule takes the problem and the normalized response and returns an
# evaluation. This is the extensible hook: skills can register bespoke grading
# without touching the evaluator core.
StructuredRule = Callable[[Problem, str], AttemptEvaluation]


@runtime_checkable
class DeterministicEvaluator(Protocol):
    """Structural interface for the deterministic grading path.

    The Evaluation Orchestrator (task 4.2) depends on this Protocol rather than a
    concrete class, so the deterministic path can be swapped or extended without
    changing orchestration.
    """

    def can_evaluate(self, problem: Problem) -> bool:
        """Return ``True`` when this problem can be graded deterministically."""
        ...

    def evaluate(self, problem: Problem, child_response: str) -> EvaluationOutcome:
        """Grade ``child_response`` against ``problem`` deterministically."""
        ...


def _outcome(evaluation: AttemptEvaluation) -> EvaluationOutcome:
    """Wrap an evaluation in a deterministic :class:`EvaluationOutcome`."""

    return EvaluationOutcome(
        evaluation=evaluation,
        confidence=_DETERMINISTIC_CONFIDENCE,
        source=EvaluationSource.DETERMINISTIC,
    )


def _default_structured_rule(problem: Problem, normalized_response: str) -> AttemptEvaluation:
    """Fallback Structured grading: normalized exact match on canonical answer.

    Structured problems without a registered custom rule are graded by comparing
    the normalized response to the normalized canonical answer. This is a
    reasonable, deterministic default; richer rules (multi-part, set-equality,
    ordering) can be registered per skill via the evaluator's rule map.
    """

    expected = normalize(problem.canonical_answer)
    if normalized_response == expected:
        return AttemptEvaluation.CORRECT
    return AttemptEvaluation.INCORRECT


class RuleBasedDeterministicEvaluator:
    """Concrete deterministic evaluator implementing :class:`DeterministicEvaluator`.

    Structured grading is pluggable: pass a mapping from ``problem.skill`` to a
    :data:`StructuredRule` to override the default exact-match behavior for
    specific skills. Everything else follows the design algorithm verbatim.
    """

    def __init__(
        self,
        structured_rules: dict[str, StructuredRule] | None = None,
        default_structured_rule: StructuredRule = _default_structured_rule,
    ) -> None:
        self._structured_rules: dict[str, StructuredRule] = dict(structured_rules or {})
        self._default_structured_rule = default_structured_rule

    def can_evaluate(self, problem: Problem) -> bool:
        """``True`` for MathNumeric/MultipleChoice/Structured, ``False`` for OpenEnded."""

        return problem.kind in _DETERMINISTIC_KINDS

    def evaluate(self, problem: Problem, child_response: str) -> EvaluationOutcome:
        """Grade an attempt following ``normalize -> no-attempt -> match kind``.

        ``OpenEnded`` problems are not graded here; callers must check
        :meth:`can_evaluate` first (the Evaluation Orchestrator does). Guarding
        against it raises rather than silently returning a bogus outcome.
        """

        if problem.kind == ProblemKind.OPEN_ENDED:
            raise ValueError(
                "OpenEnded problems are delegated to the AI Module and cannot be "
                "evaluated deterministically; check can_evaluate() first."
            )

        normalized = normalize(child_response)

        # Detect non-attempts BEFORE grading (empty / "I don't know" / hint request).
        if is_empty(normalized) or matches_no_attempt_phrase(normalized):
            return _outcome(AttemptEvaluation.NO_ATTEMPT)

        if problem.kind == ProblemKind.MATH_NUMERIC:
            return self._evaluate_math(problem, normalized)
        if problem.kind == ProblemKind.MULTIPLE_CHOICE:
            return self._evaluate_multiple_choice(problem, normalized)
        if problem.kind == ProblemKind.STRUCTURED:
            return self._evaluate_structured(problem, normalized)

        # Defensive: every deterministic kind is handled above.
        raise ValueError(f"Unsupported deterministic problem kind: {problem.kind!r}")

    def _evaluate_math(self, problem: Problem, normalized: str) -> EvaluationOutcome:
        """Parse both sides as numbers and compare; unparseable response -> UNCLEAR."""

        value = parse_number(normalized)
        if value is None:
            return _outcome(AttemptEvaluation.UNCLEAR)

        expected = parse_number(normalize(problem.canonical_answer))
        if expected is None:
            # Canonical answer is not a number — treat as unparseable comparison.
            return _outcome(AttemptEvaluation.UNCLEAR)

        if value == expected:
            return _outcome(AttemptEvaluation.CORRECT)
        return _outcome(AttemptEvaluation.INCORRECT)

    def _evaluate_multiple_choice(
        self, problem: Problem, normalized: str
    ) -> EvaluationOutcome:
        """Extract a choice label and compare; no label -> UNCLEAR."""

        choice = extract_choice_label(normalized)
        if choice is None:
            return _outcome(AttemptEvaluation.UNCLEAR)

        expected = extract_choice_label(normalize(problem.canonical_answer))
        # Canonical answers are stored as labels (e.g. "B"); fall back to a plain
        # normalized compare if it wasn't a recognizable label.
        expected_label = expected if expected is not None else normalize(problem.canonical_answer).upper()

        if choice == expected_label:
            return _outcome(AttemptEvaluation.CORRECT)
        return _outcome(AttemptEvaluation.INCORRECT)

    def _evaluate_structured(self, problem: Problem, normalized: str) -> EvaluationOutcome:
        """Apply the registered rule for this skill, else the default rule."""

        rule = self._structured_rules.get(problem.skill, self._default_structured_rule)
        return _outcome(rule(problem, normalized))

    def register_structured_rule(self, skill: str, rule: StructuredRule) -> None:
        """Register a bespoke Structured grading rule for a given skill."""

        self._structured_rules[skill] = rule
