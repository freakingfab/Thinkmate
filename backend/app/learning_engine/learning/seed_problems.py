"""In-memory seed problem bank (dummy data for the MVP).

The MVP does not yet generate or curate problems from a content pipeline, so the
Learning Service selects from this hand-authored bank of dummy problems. It
spans the three MVP subjects (Mathematics, Science, Logic) at a few difficulty
levels so ``request_next_problem`` has something at or above any completed
problem's difficulty to escalate to (Req 9.1).

Every problem carries a ``canonical_answer`` so the deterministic evaluator can
grade attempts against it in later tasks (e.g. the MathNumeric "5 boxes x 8
apples" problem answers ``"40"``). Seed :class:`HintTemplate` phrasings are
attached per problem so the AI Module has a deterministic fallback.

This module is deliberately a plain data source with no persistence or I/O: the
:class:`~app.learning_engine.learning.problem_selector.SeedProblemSelector`
reads from it, and it can later be swapped for a DB-backed or generated source
behind the same ``ProblemSelector`` protocol without touching the service.
"""

from __future__ import annotations

import uuid

from app.domain.enums import HintLevel, ProblemKind
from app.domain.models.problem import HintTemplate, Problem

__all__ = ["SEED_PROBLEMS", "seed_problems"]


def _templates(*, recall: str, concept: str, step: str, solution: str) -> list[HintTemplate]:
    """Build the progressive H1-H4 hint templates for a seed problem.

    H0 (encourage) is intentionally generic and supplied by the AI Module's
    level fallbacks, so only H1-H4 carry problem-specific phrasing here.
    """

    return [
        HintTemplate(level=HintLevel.H1_RECALL, text=recall),
        HintTemplate(level=HintLevel.H2_CONCEPT, text=concept),
        HintTemplate(level=HintLevel.H3_CONCRETE_STEP, text=step),
        HintTemplate(level=HintLevel.H4_GUIDED_SOLUTION, text=solution),
    ]


# A small, fixed bank of dummy problems. Ids are stable across process runs so
# the same seed problem keeps its identity; ``difficulty`` is used by
# ``request_next_problem`` to pick a same-or-harder next problem.
SEED_PROBLEMS: list[Problem] = [
    # ---- Mathematics ----
    Problem(
        id=uuid.UUID("11111111-1111-1111-1111-111111111101"),
        kind=ProblemKind.MATH_NUMERIC,
        subject="Mathematics",
        topic="Multiplication",
        skill="Multiplying whole numbers",
        text="There are 5 boxes and each box has 8 apples. How many apples are there in total?",
        canonical_answer="40",
        difficulty=1,
        hint_templates=_templates(
            recall="What does it mean to have 5 groups of the same size?",
            concept="When every group has the same count, which operation combines them quickly?",
            step="Try multiplying the number of boxes by the apples in each box: 5 x 8.",
            solution="5 boxes x 8 apples = 40 apples in total.",
        ),
    ),
    Problem(
        id=uuid.UUID("11111111-1111-1111-1111-111111111102"),
        kind=ProblemKind.MATH_NUMERIC,
        subject="Mathematics",
        topic="Multiplication",
        skill="Multiplying whole numbers",
        text="A theater has 12 rows with 9 seats in each row. How many seats are there?",
        canonical_answer="108",
        difficulty=2,
        hint_templates=_templates(
            recall="How many rows are there, and how many seats sit in each one?",
            concept="Equal rows of seats can be combined with multiplication.",
            step="Multiply the rows by the seats per row: 12 x 9.",
            solution="12 rows x 9 seats = 108 seats.",
        ),
    ),
    Problem(
        id=uuid.UUID("11111111-1111-1111-1111-111111111103"),
        kind=ProblemKind.MATH_NUMERIC,
        subject="Mathematics",
        topic="Fractions",
        skill="Adding fractions",
        text="What is 1/4 + 1/4? Give your answer as a fraction.",
        canonical_answer="1/2",
        difficulty=3,
        hint_templates=_templates(
            recall="Do these two fractions already share the same bottom number?",
            concept="When denominators match, you add only the top numbers.",
            step="Add the numerators over the shared denominator: (1+1)/4.",
            solution="1/4 + 1/4 = 2/4, which simplifies to 1/2.",
        ),
    ),
    # ---- Science ----
    Problem(
        id=uuid.UUID("22222222-2222-2222-2222-222222222201"),
        kind=ProblemKind.MULTIPLE_CHOICE,
        subject="Science",
        topic="States of Matter",
        skill="Identifying states of matter",
        text="Which of these is a gas at room temperature?\nA) Ice\nB) Water\nC) Oxygen",
        canonical_answer="C",
        choices=["Ice", "Water", "Oxygen"],
        difficulty=1,
        hint_templates=_templates(
            recall="Think about which of these you can see floating or pouring, and which you cannot.",
            concept="A gas has no fixed shape and spreads to fill its container.",
            step="Ice is solid and water is liquid, so which one is left?",
            solution="Oxygen (C) is a gas at room temperature.",
        ),
    ),
    Problem(
        id=uuid.UUID("22222222-2222-2222-2222-222222222202"),
        kind=ProblemKind.MULTIPLE_CHOICE,
        subject="Science",
        topic="The Solar System",
        skill="Ordering the planets",
        text="Which planet is closest to the Sun?\nA) Earth\nB) Mercury\nC) Jupiter",
        canonical_answer="B",
        choices=["Earth", "Mercury", "Jupiter"],
        difficulty=2,
        hint_templates=_templates(
            recall="Which planet do you think gets the most heat from the Sun?",
            concept="The closer a planet is to the Sun, the hotter and faster its orbit.",
            step="Earth is third and Jupiter is far out, so which is first?",
            solution="Mercury (B) is the planet closest to the Sun.",
        ),
    ),
    # ---- Logic ----
    Problem(
        id=uuid.UUID("33333333-3333-3333-3333-333333333301"),
        kind=ProblemKind.MATH_NUMERIC,
        subject="Logic",
        topic="Number Patterns",
        skill="Continuing a sequence",
        text="What number comes next in the pattern: 2, 4, 6, 8, ?",
        canonical_answer="10",
        difficulty=1,
        hint_templates=_templates(
            recall="How much bigger is each number than the one before it?",
            concept="A steady jump between numbers means you add the same amount each time.",
            step="Each step adds 2, so add 2 to the last number, 8.",
            solution="The pattern adds 2 each time, so after 8 comes 10.",
        ),
    ),
    Problem(
        id=uuid.UUID("33333333-3333-3333-3333-333333333302"),
        kind=ProblemKind.MATH_NUMERIC,
        subject="Logic",
        topic="Number Patterns",
        skill="Continuing a sequence",
        text="What number comes next in the pattern: 1, 2, 4, 8, ?",
        canonical_answer="16",
        difficulty=3,
        hint_templates=_templates(
            recall="Is each number being added to, or multiplied, to get the next one?",
            concept="When numbers grow by the same factor, you multiply rather than add.",
            step="Each number doubles, so double the last number, 8.",
            solution="Each number doubles, so after 8 comes 16.",
        ),
    ),
]


def seed_problems() -> list[Problem]:
    """Return a copy of the seed problem bank.

    A copy is returned so callers cannot mutate the shared module-level list.
    """

    return [problem.model_copy(deep=True) for problem in SEED_PROBLEMS]
