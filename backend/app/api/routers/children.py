"""Child profile endpoints (Req 2). All parent-authenticated.

Every route depends on :data:`CurrentParentId`, so the parent id is taken from
the verified bearer token and never from the request body — a parent can only
ever create, list, or select children under their own account (Req 2.5, 2.7).

* ``POST /api/children`` — create a profile (Req 2.1). Age/subject validation is
  enforced at the boundary by :class:`CreateChildProfileRequest`, so invalid
  input surfaces as ``422`` before the service is called (Req 2.2, 2.3).
* ``GET /api/children`` — list the authenticated parent's profiles (Req 2.5).
* ``POST /api/children/{id}/select`` — start a child session with no child
  password (Req 2.6); a child not owned by the parent resolves to ``404`` via
  the ``ChildProfileNotFoundError`` handler, so cross-account access is never
  confirmed (Req 2.7).
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status

from app.api.deps import CurrentParentId, UserServiceDep
from app.domain.dto import CreateChildProfileRequest
from app.domain.models.child import ChildProfile
from app.learning_engine.user.models import ChildSession

router = APIRouter(prefix="/api/children", tags=["children"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ChildProfile)
async def create_child(
    request: CreateChildProfileRequest,
    parent_id: CurrentParentId,
    users: UserServiceDep,
) -> ChildProfile:
    """Create a child profile under the authenticated parent (Req 2.1)."""

    return await users.create_child_profile(parent_id, request)


@router.get("", response_model=list[ChildProfile])
async def list_children(
    parent_id: CurrentParentId, users: UserServiceDep
) -> list[ChildProfile]:
    """List the authenticated parent's child profiles (Req 2.5)."""

    return await users.list_child_profiles(parent_id)


@router.post("/{child_id}/select", response_model=ChildSession)
async def select_child(
    child_id: UUID, parent_id: CurrentParentId, users: UserServiceDep
) -> ChildSession:
    """Start a child session for an owned profile, no child password (Req 2.6)."""

    return await users.select_child_profile(parent_id, child_id)


__all__ = ["router"]
