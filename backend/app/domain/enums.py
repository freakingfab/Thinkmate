"""Shared domain enumerations for ThinkMate.

These enums are the vocabulary of the deterministic Learning Engine and the
isolated AI Module. They live in their own dedicated module so both packages can
depend on a single, stable definition without creating a circular dependency
between ``learning_engine`` and ``ai_module``.

Naming and values match the design document exactly. In particular:

* ``HintLevel`` is an :class:`enum.IntEnum` so hint escalation can be compared
  and bounded with ordinary ``<``/``>``/``max`` operators (H0..H4).
* The string-valued enums use the exact wire values from the design's data
  models and SQL schema (e.g. ``ProblemKind.MATH_NUMERIC == "MathNumeric"``),
  so persisted rows and API payloads stay stable.
"""

from __future__ import annotations

from enum import Enum, IntEnum

__all__ = [
    "HintLevel",
    "LearningMode",
    "SessionResult",
    "AttemptEvaluation",
    "ProblemKind",
    "EvaluationSource",
    "ExploreKind",
]


class HintLevel(IntEnum):
    """Progressive assistance levels, ordered from gentlest to most guided.

    Ordering matters: the Hint Engine enforces monotonic, bounded escalation
    (``H0`` -> ``H4``, never regressing within a problem), which relies on the
    integer ordering provided by :class:`enum.IntEnum`.
    """

    H0_ENCOURAGE = 0
    H1_RECALL = 1
    H2_CONCEPT = 2
    H3_CONCRETE_STEP = 3
    H4_GUIDED_SOLUTION = 4


class LearningMode(Enum):
    """The three MVP learning modes."""

    SOLVE = "Solve"
    EXPLORE = "Explore"
    CHALLENGE = "Challenge"


class SessionResult(Enum):
    """Terminal (or in-flight) outcome of a learning session.

    ``final_result`` is derived as a pure function of ``hints_used`` and
    ``current_hint_level`` once a session completes.
    """

    IN_PROGRESS = "InProgress"
    SOLVED_INDEPENDENTLY = "SolvedIndependently"
    SOLVED_WITH_HINTS = "SolvedWithHints"
    NEEDED_SOLUTION = "NeededSolution"
    ABANDONED = "Abandoned"


class AttemptEvaluation(Enum):
    """The exhaustive set of evaluations an attempt can receive.

    Every attempt is classified as exactly one of these values, whether it was
    graded deterministically or by the AI Module.
    """

    CORRECT = "CORRECT"
    PARTIALLY_CORRECT = "PARTIALLY_CORRECT"
    INCORRECT = "INCORRECT"
    UNCLEAR = "UNCLEAR"
    NO_ATTEMPT = "NO_ATTEMPT"


class ProblemKind(Enum):
    """How a problem is evaluated.

    ``MATH_NUMERIC``, ``MULTIPLE_CHOICE`` and ``STRUCTURED`` are handled by the
    deterministic evaluator; only ``OPEN_ENDED`` falls through to the AI Module.
    """

    MATH_NUMERIC = "MathNumeric"
    MULTIPLE_CHOICE = "MultipleChoice"
    STRUCTURED = "Structured"
    OPEN_ENDED = "OpenEnded"


class ExploreKind(Enum):
    """The three shapes an Explore-mode response can take (Req 4.2-4.4).

    Explore is the one mode where the *child* asks the question. The AI Module's
    intent + safety verdict routes the question to exactly one of these:

    * ``GUIDING_QUESTION`` — the question is a learnable concept, so the child is
      guided toward discovering the answer and the answer is never revealed
      (Req 4.2).
    * ``FACTUAL_ANSWER`` — the question is factual curiosity (Exception_3), so the
      child gets a direct factual answer *with* added context (Req 4.3).
    * ``SAFE_ESCALATION`` — the question was flagged unsafe, so a predefined safe
      escalation message is returned and the ``LlmProvider`` is never called
      (Req 4.4).
    """

    GUIDING_QUESTION = "GuidingQuestion"
    FACTUAL_ANSWER = "FactualAnswer"
    SAFE_ESCALATION = "SafeEscalation"


class EvaluationSource(Enum):
    """Where an evaluation outcome came from.

    Deterministic outcomes always carry confidence ``1.0``; LLM outcomes carry
    the model's reported confidence.
    """

    DETERMINISTIC = "Deterministic"
    LLM = "Llm"
