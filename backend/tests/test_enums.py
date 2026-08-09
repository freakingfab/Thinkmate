"""Smoke tests proving the test harness works and the enums import cleanly.

These verify the enum values match the design document exactly (wire values,
ordering) and that Hypothesis is wired up. Richer domain tests arrive in later
tasks.
"""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from app.domain import (
    AttemptEvaluation,
    EvaluationSource,
    HintLevel,
    LearningMode,
    ProblemKind,
    SessionResult,
)


def test_hint_level_is_ordered_h0_to_h4() -> None:
    assert [level.value for level in HintLevel] == [0, 1, 2, 3, 4]
    assert HintLevel.H0_ENCOURAGE < HintLevel.H4_GUIDED_SOLUTION
    assert max(HintLevel.H1_RECALL, HintLevel.H3_CONCRETE_STEP) is HintLevel.H3_CONCRETE_STEP


def test_problem_kind_wire_values_match_design() -> None:
    assert ProblemKind.MATH_NUMERIC.value == "MathNumeric"
    assert ProblemKind.MULTIPLE_CHOICE.value == "MultipleChoice"
    assert ProblemKind.STRUCTURED.value == "Structured"
    assert ProblemKind.OPEN_ENDED.value == "OpenEnded"


def test_learning_mode_and_session_result_values() -> None:
    assert {m.value for m in LearningMode} == {"Solve", "Explore", "Challenge"}
    assert {r.value for r in SessionResult} == {
        "InProgress",
        "SolvedIndependently",
        "SolvedWithHints",
        "NeededSolution",
        "Abandoned",
    }


def test_attempt_evaluation_and_source_values() -> None:
    assert {e.value for e in AttemptEvaluation} == {
        "CORRECT",
        "PARTIALLY_CORRECT",
        "INCORRECT",
        "UNCLEAR",
        "NO_ATTEMPT",
    }
    assert {s.value for s in EvaluationSource} == {"Deterministic", "Llm"}


@given(st.sampled_from(list(HintLevel)))
def test_hint_level_never_exceeds_h4(level: HintLevel) -> None:
    # A trivial property to confirm Hypothesis is configured and collecting.
    assert HintLevel.H0_ENCOURAGE <= level <= HintLevel.H4_GUIDED_SOLUTION
