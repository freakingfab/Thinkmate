"""Domain-exception → HTTP mapping, registered as FastAPI exception handlers.

The services raise transport-agnostic domain errors (``DuplicateEmailError``,
``InvalidCredentialsError``, ``SessionNotFoundError`` …). Keeping the HTTP
translation here — rather than sprinkling ``try/except`` across every router —
means the routers read as the happy path and the status-code policy lives in one
place:

* :class:`DuplicateEmailError` → ``409 Conflict``
* :class:`InvalidCredentialsError` → ``401 Unauthorized``
* :class:`ChildProfileNotFoundError` → ``404 Not Found`` (a child not owned by
  the parent is indistinguishable from a missing one, so cross-account access is
  never confirmed)
* :class:`SessionNotFoundError` → ``404 Not Found``
* :class:`SessionNotInProgressError` → ``409 Conflict``
* :class:`ProblemUnavailableError` → ``404 Not Found``

Pydantic ``ValidationError`` at the request boundary (e.g. an out-of-range age
or a disallowed subject) is already handled by FastAPI as ``422`` and needs no
mapping here.
"""

from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.learning_engine.learning.errors import (
    ProblemUnavailableError,
    SessionNotFoundError,
    SessionNotInProgressError,
)
from app.learning_engine.user.errors import (
    ChildProfileNotFoundError,
    DuplicateEmailError,
    InvalidCredentialsError,
)


def _json(status_code: int, message: str) -> JSONResponse:
    """Build a uniform error body so clients get a predictable shape."""

    return JSONResponse(status_code=status_code, content={"detail": message})


def register_exception_handlers(app: FastAPI) -> None:
    """Register domain-error → HTTP-status handlers on ``app``.

    Called once from :func:`app.main.create_app`. Each handler translates one
    domain error into the status code documented above; the error's own message
    is surfaced as ``detail``.
    """

    @app.exception_handler(DuplicateEmailError)
    async def _duplicate_email(_: Request, exc: DuplicateEmailError) -> JSONResponse:
        return _json(status.HTTP_409_CONFLICT, str(exc))

    @app.exception_handler(InvalidCredentialsError)
    async def _invalid_credentials(
        _: Request, exc: InvalidCredentialsError
    ) -> JSONResponse:
        return _json(status.HTTP_401_UNAUTHORIZED, str(exc))

    @app.exception_handler(ChildProfileNotFoundError)
    async def _child_not_found(
        _: Request, exc: ChildProfileNotFoundError
    ) -> JSONResponse:
        return _json(status.HTTP_404_NOT_FOUND, str(exc))

    @app.exception_handler(SessionNotFoundError)
    async def _session_not_found(
        _: Request, exc: SessionNotFoundError
    ) -> JSONResponse:
        return _json(status.HTTP_404_NOT_FOUND, str(exc))

    @app.exception_handler(SessionNotInProgressError)
    async def _session_not_in_progress(
        _: Request, exc: SessionNotInProgressError
    ) -> JSONResponse:
        return _json(status.HTTP_409_CONFLICT, str(exc))

    @app.exception_handler(ProblemUnavailableError)
    async def _problem_unavailable(
        _: Request, exc: ProblemUnavailableError
    ) -> JSONResponse:
        return _json(status.HTTP_404_NOT_FOUND, str(exc))


__all__ = ["register_exception_handlers"]
