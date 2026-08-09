"""Domain errors raised by the Learning Service.

These are transport-agnostic: the service layer raises them on invalid input or
missing state, and the API layer (a later task) maps them onto HTTP responses.
Keeping them small and specific lets callers distinguish an unknown session from
an exhausted problem bank without string matching.
"""

from __future__ import annotations


class LearningServiceError(Exception):
    """Base class for all Learning Service domain errors."""


class SessionNotFoundError(LearningServiceError):
    """Raised when a session id does not resolve to a stored session.

    Used by ``request_next_problem`` (and later ``submit_attempt`` /
    ``submit_explanation``) when the referenced session cannot be loaded.
    """

    def __init__(self, session_id: object) -> None:
        self.session_id = session_id
        super().__init__(f"No learning session '{session_id}' exists.")


class SessionNotInProgressError(LearningServiceError):
    """Raised when an attempt targets a session that is no longer in progress.

    ``submit_attempt`` guards on ``final_result == IN_PROGRESS`` (design
    precondition): once a session has completed, further attempts are rejected
    rather than silently mutating a finished session (Req 3.3).
    """

    def __init__(self, session_id: object, current_result: object) -> None:
        self.session_id = session_id
        self.current_result = current_result
        super().__init__(
            f"Learning session '{session_id}' is not in progress "
            f"(final_result={current_result!r}); no further attempts are accepted."
        )


class ProblemUnavailableError(LearningServiceError):
    """Raised when no problem satisfies the requested selection criteria.

    Surfaces when the problem bank has nothing for the requested
    subject/topic/skill (or nothing at or above a required difficulty). With the
    seed bank this indicates an unsupported subject/topic combination.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message)


__all__ = [
    "LearningServiceError",
    "SessionNotFoundError",
    "SessionNotInProgressError",
    "ProblemUnavailableError",
]
