"""Problem selection — choosing which :class:`Problem` a session presents.

The Learning Service does not know *how* problems are sourced; it depends on the
:class:`ProblemSelector` protocol so the source can evolve (seed data now, a
DB-backed or LLM-generated bank later) without touching orchestration. This is
the same "depend on an abstraction" seam used for the AI Module.

Two selection queries cover the current needs:

* :meth:`select` — pick a starting problem for a (subject, topic, skill), used by
  ``start_session`` (Req 3.1, 5.1).
* :meth:`select_next` — pick a problem with ``difficulty >= min_difficulty``,
  used by ``request_next_problem`` to gradually increase the challenge (Req 9.1).

:class:`SeedProblemSelector` implements both against the in-memory
:mod:`seed_problems` bank (dummy data for the MVP).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from app.domain.models.problem import Problem
from app.learning_engine.learning.errors import ProblemUnavailableError
from app.learning_engine.learning.seed_problems import seed_problems

__all__ = ["ProblemSelector", "SeedProblemSelector"]


@runtime_checkable
class ProblemSelector(Protocol):
    """Structural interface for choosing problems for a learning session.

    Implementations own the problem source (seed data, database, generator). The
    Learning Service depends only on this protocol so the source is swappable.
    """

    def select(self, *, subject: str, topic: str, skill: str) -> Problem:
        """Pick a starting problem for the given taxonomy.

        :raises ProblemUnavailableError: if nothing matches.
        """
        ...

    def select_next(
        self,
        *,
        subject: str,
        topic: str,
        skill: str,
        min_difficulty: int,
        exclude_id: object | None = None,
    ) -> Problem:
        """Pick a same-or-harder next problem (``difficulty >= min_difficulty``).

        :raises ProblemUnavailableError: if nothing at or above the difficulty
            matches.
        """
        ...


class SeedProblemSelector:
    """A :class:`ProblemSelector` backed by the in-memory seed problem bank.

    Uses dummy seed data (:mod:`seed_problems`) so the learning loop is fully
    exercisable without a curated content store. Selection is deterministic:
    problems are filtered by taxonomy and ordered by difficulty, and the first
    match is returned, so the same request yields a stable problem.
    """

    def __init__(self, problems: list[Problem] | None = None) -> None:
        self._problems = problems if problems is not None else seed_problems()

    def _matching(self, *, subject: str, topic: str, skill: str) -> list[Problem]:
        """Return seed problems matching the taxonomy, ordered by difficulty.

        Matching is scoped narrowest-first: an exact (subject, topic, skill)
        match is preferred, but if a skill has no problems we fall back to the
        topic, then the subject, so a valid subject/topic always yields
        something rather than an empty result.
        """

        def ordered(candidates: list[Problem]) -> list[Problem]:
            return sorted(candidates, key=lambda p: (p.difficulty, str(p.id)))

        by_skill = [
            p
            for p in self._problems
            if p.subject == subject and p.topic == topic and p.skill == skill
        ]
        if by_skill:
            return ordered(by_skill)

        by_topic = [p for p in self._problems if p.subject == subject and p.topic == topic]
        if by_topic:
            return ordered(by_topic)

        by_subject = [p for p in self._problems if p.subject == subject]
        return ordered(by_subject)

    def select(self, *, subject: str, topic: str, skill: str) -> Problem:
        """Return the easiest matching problem for the taxonomy (Req 3.1).

        Ordering by difficulty means a fresh session starts at the gentlest
        available problem for the requested skill.
        """

        candidates = self._matching(subject=subject, topic=topic, skill=skill)
        if not candidates:
            raise ProblemUnavailableError(
                f"No seed problem available for subject={subject!r}, "
                f"topic={topic!r}, skill={skill!r}."
            )
        return candidates[0].model_copy(deep=True)

    def select_next(
        self,
        *,
        subject: str,
        topic: str,
        skill: str,
        min_difficulty: int,
        exclude_id: object | None = None,
    ) -> Problem:
        """Return a same-or-harder problem, preferring a new, gradual step up.

        Implements Req 9.1: the chosen problem's difficulty is ``>=
        min_difficulty`` (the completed problem's difficulty). To keep the
        experience progressing we prefer, in order:

        1. a *different* problem at or above ``min_difficulty`` (the easiest such,
           so the step up is gradual), then
        2. any problem at or above ``min_difficulty`` (falling back to the same
           problem only when the bank has no other same-or-harder option).

        :raises ProblemUnavailableError: if no matching problem reaches the
            required difficulty.
        """

        candidates = self._matching(subject=subject, topic=topic, skill=skill)
        eligible = [p for p in candidates if p.difficulty >= min_difficulty]
        if not eligible:
            raise ProblemUnavailableError(
                f"No seed problem with difficulty >= {min_difficulty} for "
                f"subject={subject!r}, topic={topic!r}, skill={skill!r}."
            )

        fresh = [p for p in eligible if exclude_id is None or p.id != exclude_id]
        chosen = fresh[0] if fresh else eligible[0]
        return chosen.model_copy(deep=True)
