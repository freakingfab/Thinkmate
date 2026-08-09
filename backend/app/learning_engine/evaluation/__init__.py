"""Evaluation domain of the Learning Engine.

Responsibility: route each attempt to the cheapest, most reliable evaluator.
Deterministic validators (math, multiple choice, structured) run first and
always report confidence 1.0 with no LLM call; only open-ended reasoning is
delegated to the AI Module through a provider-agnostic port.

Modules:

* :mod:`no_attempt` — text normalization and no-attempt detection (the
  pre-grading stage).
* :mod:`parsing` — value extraction (``parse_number``, ``extract_choice_label``).
* :mod:`deterministic` — the :class:`DeterministicEvaluator` Protocol and the
  concrete rule-based evaluator (``can_evaluate`` / ``evaluate``).
* :mod:`ports` — the :class:`OpenEndedEvaluator` port (the AI Module seam) and
  its deterministic :class:`UnclearOpenEndedEvaluator` fallback.
* :mod:`orchestrator` — the :class:`EvaluationOrchestrator`, which routes each
  attempt deterministic-first and delegates OpenEnded reasoning to the port.
"""

from app.learning_engine.evaluation.deterministic import (
    DeterministicEvaluator,
    RuleBasedDeterministicEvaluator,
    StructuredRule,
)
from app.learning_engine.evaluation.no_attempt import (
    is_empty,
    matches_no_attempt_phrase,
    normalize,
)
from app.learning_engine.evaluation.orchestrator import EvaluationOrchestrator
from app.learning_engine.evaluation.parsing import extract_choice_label, parse_number
from app.learning_engine.evaluation.ports import (
    OpenEndedEvaluator,
    UnclearOpenEndedEvaluator,
)

__all__ = [
    "DeterministicEvaluator",
    "RuleBasedDeterministicEvaluator",
    "StructuredRule",
    "EvaluationOrchestrator",
    "OpenEndedEvaluator",
    "UnclearOpenEndedEvaluator",
    "normalize",
    "is_empty",
    "matches_no_attempt_phrase",
    "parse_number",
    "extract_choice_label",
]
