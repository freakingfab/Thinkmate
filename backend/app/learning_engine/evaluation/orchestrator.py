"""The Evaluation Orchestrator: deterministic-first routing.

This component owns the routing decision the design calls for: send each attempt
to "the cheapest, most reliable evaluator." Concretely (Req 7.1, 7.2):

* If the deterministic evaluator ``can_evaluate`` the problem
  (MathNumeric / MultipleChoice / Structured), grade it in pure Python — no LLM
  call, confidence ``1.0``.
* Otherwise (OpenEnded reasoning) delegate to the injected
  :class:`OpenEndedEvaluator` port, returning its outcome with the model
  confidence.

The orchestrator depends on two *abstractions* — the
:class:`DeterministicEvaluator` Protocol and the :class:`OpenEndedEvaluator`
port — both supplied via constructor injection. It never imports a concrete AI
implementation, keeping the deterministic Learning Engine independent of the AI
Module (design principle 4; Req 16.2). Sensible defaults are provided so the
orchestrator is fully functional standalone: a
:class:`RuleBasedDeterministicEvaluator` and the deterministic
:class:`UnclearOpenEndedEvaluator` fallback (Req 16.4). The concrete AI-backed
open-ended evaluator is wired in later (task 9.5) by passing it to the
constructor.
"""

from __future__ import annotations

from app.domain.models.problem import Problem
from app.domain.value_objects import EvaluationOutcome

from app.learning_engine.evaluation.deterministic import (
    DeterministicEvaluator,
    RuleBasedDeterministicEvaluator,
)
from app.learning_engine.evaluation.ports import (
    OpenEndedEvaluator,
    UnclearOpenEndedEvaluator,
)

__all__ = ["EvaluationOrchestrator"]


class EvaluationOrchestrator:
    """Routes attempts to the deterministic path or the open-ended port.

    Parameters
    ----------
    deterministic_evaluator:
        The deterministic grading path. Defaults to a
        :class:`RuleBasedDeterministicEvaluator`.
    open_ended_evaluator:
        The port used for OpenEnded problems. Defaults to the deterministic
        :class:`UnclearOpenEndedEvaluator`, so the orchestrator works standalone
        before the AI Module is wired (task 9.5) and degrades gracefully when the
        AI Module is unavailable (Req 16.4).
    """

    def __init__(
        self,
        deterministic_evaluator: DeterministicEvaluator | None = None,
        open_ended_evaluator: OpenEndedEvaluator | None = None,
    ) -> None:
        self._deterministic: DeterministicEvaluator = (
            deterministic_evaluator or RuleBasedDeterministicEvaluator()
        )
        self._open_ended: OpenEndedEvaluator = (
            open_ended_evaluator or UnclearOpenEndedEvaluator()
        )

    async def evaluate(self, problem: Problem, child_response: str) -> EvaluationOutcome:
        """Evaluate a single attempt, preferring the deterministic path.

        When the deterministic evaluator ``can_evaluate`` the problem, its
        synchronous grading is used directly (no LLM, confidence ``1.0`` — Req
        7.1). Otherwise the attempt is delegated to the injected open-ended port
        (Req 7.2). The method is ``async`` because open-ended delegation crosses
        the AI Module boundary; the deterministic branch simply returns without
        awaiting any I/O.
        """

        if self._deterministic.can_evaluate(problem):
            return self._deterministic.evaluate(problem, child_response)

        return await self._open_ended.evaluate(problem, child_response)
