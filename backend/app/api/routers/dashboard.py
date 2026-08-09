"""Parent dashboard endpoint (Req 12). Parent-authenticated.

Exposes the single dashboard read the design's API contract lists:

* ``GET /api/parents/{parent_id}/dashboard`` — aggregate behavior indicators for
  the parent's child/children (Req 12.1, 12.2), optionally scoped to one child
  via ``?child_id=``.

Authorization is enforced at two layers (Req 12.4):

1. The path ``parent_id`` must equal the authenticated parent id carried by the
   bearer token (:data:`CurrentParentId`); a mismatch is rejected as ``403`` so a
   parent can never read another account's dashboard even with a valid token.
2. When ``?child_id=`` is supplied the
   :class:`~app.learning_engine.learning.dashboard_service.DashboardService`
   re-checks that the child belongs to the authenticated parent, raising
   :class:`ChildProfileNotFoundError` (mapped to ``404``) for a foreign or
   missing child so cross-account access is never confirmed.

The response is a :class:`DashboardResponse` of supportive behavior indicators;
by construction it carries no intelligence score or ranking (Req 12.3).
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentParentId, DashboardServiceDep
from app.domain.dashboard import DashboardResponse

router = APIRouter(prefix="/api/parents", tags=["dashboard"])


@router.get("/{parent_id}/dashboard", response_model=DashboardResponse)
async def get_dashboard(
    parent_id: UUID,
    current_parent_id: CurrentParentId,
    dashboard: DashboardServiceDep,
    child_id: UUID | None = None,
) -> DashboardResponse:
    """Return the parent dashboard aggregate (Req 12.1-12.4).

    Rejects a path ``parent_id`` that does not match the authenticated parent as
    ``403`` (Req 12.4), then delegates to the service, which scopes the aggregate
    to the parent's children and (for ``?child_id=``) re-verifies ownership.
    """

    if parent_id != current_parent_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view this dashboard.",
        )

    return await dashboard.get_dashboard(current_parent_id, child_id=child_id)


__all__ = ["router"]
