"""Learning loop endpoints (Req 3, 8, 9) plus the Explore Q&A route (Req 4).

All routes are parent-authenticated via :data:`CurrentParentId`: in the MVP a
child works under a verified parent account, so requiring the parent token here
keeps every session action scoped to an authenticated account (see the module's
auth note in the task report). The parent id is not yet used to re-check child
ownership per request — that finer-grained check is a later hardening step — but
no session endpoint is reachable without a valid parent token.

Endpoints:

* ``POST /api/sessions`` — start a Solve/Challenge session and return its state
  (Req 3.1, 5.1). Explore mode has no problem to grade and is served by
  ``POST /api/explore`` instead.
* ``GET /api/sessions/{id}`` — read current session state.
* ``POST /api/sessions/{id}/attempts`` — submit an attempt → evaluation + hint
  (Req 3.2, 3.4); a not-in-progress session is rejected as ``409`` (Req 3.3).
* ``POST /api/sessions/{id}/explanation`` — submit an explanation → score +
  feedback (Req 8.2).
* ``POST /api/sessions/{id}/next`` — Try Again on a same-or-harder problem (Req
  9.1, 9.2).
* ``POST /api/explore`` — Explore-mode question → guiding question / factual
  answer / safe escalation (Req 4.1-4.4). It returns an :class:`ExploreResponse`
  rather than a session, so it is a distinct route kept clean and RESTful.
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status
from pydantic import BaseModel

from app.api.deps import CurrentParentId, LearningServiceDep
from app.domain.dto import (
    AttemptResult,
    ExplanationResult,
    ExploreRequest,
    ExploreResponse,
    StartSessionRequest,
)
from app.domain.models.session import LearningSession

router = APIRouter(tags=["sessions"])


class SubmitAttemptRequest(BaseModel):
    """Body for submitting an attempt: the child's raw response (Req 3.2)."""

    child_response: str


class SubmitExplanationRequest(BaseModel):
    """Body for submitting an explanation of the child's reasoning (Req 8.2)."""

    child_explanation: str


@router.post(
    "/api/sessions",
    status_code=status.HTTP_201_CREATED,
    response_model=LearningSession,
)
async def start_session(
    request: StartSessionRequest,
    _parent_id: CurrentParentId,
    learning: LearningServiceDep,
) -> LearningSession:
    """Start a Solve/Challenge session and return its initial state (Req 3.1)."""

    return await learning.start_session(request)


@router.get("/api/sessions/{session_id}", response_model=LearningSession)
async def get_session(
    session_id: UUID,
    _parent_id: CurrentParentId,
    learning: LearningServiceDep,
) -> LearningSession:
    """Return the current state of a session (Req 3.x read path)."""

    return await learning.get_session(session_id)


@router.post("/api/sessions/{session_id}/attempts", response_model=AttemptResult)
async def submit_attempt(
    session_id: UUID,
    request: SubmitAttemptRequest,
    _parent_id: CurrentParentId,
    learning: LearningServiceDep,
) -> AttemptResult:
    """Submit an attempt → evaluation and (if not correct) a hint (Req 3.2-3.4)."""

    return await learning.submit_attempt(session_id, request.child_response)


@router.post("/api/sessions/{session_id}/explanation", response_model=ExplanationResult)
async def submit_explanation(
    session_id: UUID,
    request: SubmitExplanationRequest,
    _parent_id: CurrentParentId,
    learning: LearningServiceDep,
) -> ExplanationResult:
    """Submit an explanation → understanding score + feedback (Req 8.2-8.4)."""

    return await learning.submit_explanation(session_id, request.child_explanation)


@router.post("/api/sessions/{session_id}/next", response_model=LearningSession)
async def next_problem(
    session_id: UUID,
    _parent_id: CurrentParentId,
    learning: LearningServiceDep,
) -> LearningSession:
    """Try Again: start a fresh session on a same-or-harder problem (Req 9.1, 9.2)."""

    return await learning.request_next_problem(session_id)


@router.post("/api/explore", response_model=ExploreResponse)
async def explore(
    request: ExploreRequest,
    _parent_id: CurrentParentId,
    learning: LearningServiceDep,
) -> ExploreResponse:
    """Answer an Explore-mode question via the AI Module (Req 4.1-4.4).

    Returns an :class:`ExploreResponse` (guiding question, factual answer, or
    safe escalation) rather than a session — Explore has nothing to grade.
    """

    return await learning.explore(request)


__all__ = ["router"]
