"""Pure result derivation for a completed learning session.

The terminal :class:`~app.domain.enums.SessionResult` is derived — never stored
by hand — as a pure function of two session fields: ``hints_used`` and
``current_hint_level``. Keeping this a pure function (no I/O, no DB) means the
Learning Engine owns the rule and it can be exhaustively property-tested in
isolation (see task 5.2).

Formal specification (design.md, "Key Functions with Formal Specifications"):

**Preconditions:** the session has at least one CORRECT attempt.
**Postconditions:**
    * ``hints_used == 0``                                  ⟹ ``SolvedIndependently``
    * ``hints_used > 0 ∧ current_hint_level < H4``         ⟹ ``SolvedWithHints``
    * ``current_hint_level == H4``                         ⟹ ``NeededSolution``
"""

from __future__ import annotations

from app.domain.enums import HintLevel, SessionResult
from app.domain.models.session import LearningSession

__all__ = ["derive_result"]


def derive_result(session: LearningSession) -> SessionResult:
    """Derive the terminal session result from hint usage.

    This is a pure function of ``session.hints_used`` and
    ``session.current_hint_level`` (Req 10.3). The three outcomes partition the
    space of solved sessions:

    * No hints used → the child solved it independently (Req 10.4).
    * Hints used but escalation never reached the guided solution → solved with
      hints (Req 10.5).
    * Escalation reached ``H4_GUIDED_SOLUTION`` → the system had to walk the
      child through it (Req 10.6).

    Note the ``H4`` check takes precedence: reaching the guided solution means
    ``NeededSolution`` regardless of the ``hints_used`` count.

    :param session: a completed session with at least one CORRECT attempt.
    :returns: the derived :class:`SessionResult`.
    """
    if session.current_hint_level == HintLevel.H4_GUIDED_SOLUTION:
        return SessionResult.NEEDED_SOLUTION
    if session.hints_used == 0:
        return SessionResult.SOLVED_INDEPENDENTLY
    return SessionResult.SOLVED_WITH_HINTS
