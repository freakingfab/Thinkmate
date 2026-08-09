"""Engine-level progress aggregation and pure progress metrics.

This module owns the *in-memory* aggregation shape the Learning Engine reasons
about, plus the pure metric functions computed over it. These are deliberately
distinct from the persisted ``progress`` ORM rows (task 6): this is the
engine-level view (counters + derived metrics), the ORM is the storage view.

Two lightweight aggregation models live here:

* :class:`TopicProgress` — per-topic counters (solved-independent,
  solved-with-hints, needed-solution, explanation-success). This mirrors the
  per-topic ``progress`` table columns and satisfies Req 11.4.
* :class:`ChildProgress` — a child's totals, either standalone counters or
  aggregated from a set of :class:`TopicProgress` rows.

The metric :func:`compute_independent_solve_rate` is a pure function (no I/O,
no DB) so it can be property-tested for its bounds (see task 5.3).
"""

from __future__ import annotations

from collections.abc import Iterable

from pydantic import BaseModel, Field

from app.domain.enums import SessionResult

__all__ = [
    "TopicProgress",
    "ChildProgress",
    "compute_independent_solve_rate",
]


class TopicProgress(BaseModel):
    """Per-topic learning-outcome counters for a single child.

    The three "solved" counters partition solved sessions by how much help was
    needed; ``explanation_success`` counts explain-your-answer wins separately
    (it is not a solve outcome and so is excluded from ``total_solved``).
    Mirrors the ``progress`` table columns (Req 11.4).
    """

    topic: str
    solved_independent: int = Field(default=0, ge=0)
    solved_with_hints: int = Field(default=0, ge=0)
    needed_solution: int = Field(default=0, ge=0)
    explanation_success: int = Field(default=0, ge=0)

    @property
    def total_solved(self) -> int:
        """Total solved problems for this topic across all assistance levels."""
        return self.solved_independent + self.solved_with_hints + self.needed_solution

    def record_result(self, result: SessionResult) -> None:
        """Increment the counter matching a completed session's result.

        Only the three terminal *solved* results move a counter; ``IN_PROGRESS``
        and ``ABANDONED`` are intentionally ignored (they are not solves).
        """
        if result is SessionResult.SOLVED_INDEPENDENTLY:
            self.solved_independent += 1
        elif result is SessionResult.SOLVED_WITH_HINTS:
            self.solved_with_hints += 1
        elif result is SessionResult.NEEDED_SOLUTION:
            self.needed_solution += 1

    def record_explanation_success(self) -> None:
        """Increment the explanation-success counter (Req 8.3)."""
        self.explanation_success += 1


class ChildProgress(BaseModel):
    """A child's aggregate progress counters across all topics.

    ``ChildProgress`` can be used directly (incrementing its own counters) or
    built from per-topic rows via :meth:`from_topics`, which is how the
    Independent Solve Rate is computed over a child's whole history.
    """

    solved_independent: int = Field(default=0, ge=0)
    solved_with_hints: int = Field(default=0, ge=0)
    needed_solution: int = Field(default=0, ge=0)
    explanation_success: int = Field(default=0, ge=0)

    @property
    def total_solved(self) -> int:
        """Sum of all solved problems regardless of assistance level.

        This is the denominator for the Independent Solve Rate. It is ``0`` when
        the child has not solved anything yet, which the rate function handles
        explicitly to avoid divide-by-zero (Req 11.2).
        """
        return self.solved_independent + self.solved_with_hints + self.needed_solution

    @classmethod
    def from_topics(cls, topics: Iterable[TopicProgress]) -> ChildProgress:
        """Aggregate a set of per-topic rows into a single child total."""
        aggregate = cls()
        for topic in topics:
            aggregate.solved_independent += topic.solved_independent
            aggregate.solved_with_hints += topic.solved_with_hints
            aggregate.needed_solution += topic.needed_solution
            aggregate.explanation_success += topic.explanation_success
        return aggregate


def compute_independent_solve_rate(child_progress: ChildProgress) -> float:
    """Compute the fraction of solved problems solved with no hints.

    Formal specification (design.md):

    * Precondition: ``total_solved >= 0`` (guaranteed by non-negative counters).
    * If ``total_solved == 0`` → return ``0.0`` (avoid divide-by-zero, Req 11.2).
    * Else → ``solved_independent / total_solved``, which lies in ``[0.0, 1.0]``
      because ``0 <= solved_independent <= total_solved`` (Req 11.1, 11.3).

    :param child_progress: the child's aggregate counters.
    :returns: the Independent Solve Rate, a float in ``[0.0, 1.0]``.
    """
    total_solved = child_progress.total_solved
    if total_solved == 0:
        return 0.0
    return child_progress.solved_independent / total_solved
