"""Internal engine value objects (frozen dataclasses).

These are *not* persisted rows or API payloads — they are immutable inputs and
outputs that flow between the deterministic Learning Engine components:

* :class:`HintSelectionState` — the read-only snapshot the Hint Engine's
  ``select_hint_level`` consumes. Frozen so hint selection stays a pure function
  of its input.
* :class:`EvaluationOutcome` — what the Evaluation Orchestrator returns.
  Deterministic outcomes always carry ``confidence == 1.0``.

They are kept separate from ``app.domain.models`` (Pydantic) because they are
lightweight internal carriers, not validated persistence/transport models.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.enums import AttemptEvaluation, EvaluationSource, HintLevel


@dataclass(frozen=True)
class HintSelectionState:
    """Immutable snapshot of session state used to select a hint level.

    Passed to ``HintEngine.select_hint_level``; keeping it frozen guarantees the
    selection routine cannot mutate session state and stays deterministic.
    """

    current_level: HintLevel
    attempt_count: int
    last_answer: str | None
    consecutive_failures: int
    topic: str
    skill: str
    last_evaluation: AttemptEvaluation


@dataclass(frozen=True)
class EvaluationOutcome:
    """The result of evaluating a single attempt.

    ``confidence`` is ``1.0`` for deterministic outcomes and the model's reported
    confidence for LLM outcomes; ``source`` records which path produced it.
    """

    evaluation: AttemptEvaluation
    confidence: float  # 1.0 for deterministic; model confidence otherwise
    source: EvaluationSource


__all__ = ["HintSelectionState", "EvaluationOutcome"]
