"""FastAPI dependencies for the API layer.

These wire the transport boundary to the Learning Engine without leaking any
persistence or crypto details into the routers:

* :func:`get_db_session` re-exports the async session dependency so routers
  depend on the API layer rather than reaching into ``infrastructure`` directly.
* :func:`get_user_service` / :func:`get_learning_service` construct the two
  services from a request-scoped :class:`AsyncSession`. Each service opens its
  own repositories internally, so a router only ever asks for the service it
  needs.
* :func:`require_parent_id` enforces parent authentication: it extracts the
  Bearer token, decodes it via :func:`decode_access_token`, and returns the
  authenticated parent id — raising ``401`` on a missing or invalid token. Every
  parent-scoped endpoint (child create/list/select, all session endpoints)
  depends on it, so an unauthenticated request never reaches a service.
"""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.infrastructure.db.session import get_session
from app.learning_engine.learning.dashboard_service import DashboardService
from app.learning_engine.learning.service import LearningService
from app.learning_engine.user.security import decode_access_token
from app.learning_engine.user.service import UserService

# ``auto_error=False`` so a missing credential surfaces as our own descriptive
# 401 (with a WWW-Authenticate header) rather than FastAPI's terse 403.
_bearer_scheme = HTTPBearer(auto_error=False)


async def get_db_session(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AsyncSession:
    """Provide the request-scoped async DB session.

    A thin passthrough over the infrastructure dependency so routers and the
    service-constructing dependencies below depend only on the API layer.
    """

    return session


def get_settings_dep() -> Settings:
    """Provide process settings as a dependency (overridable in tests)."""

    return get_settings()


async def get_user_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserService:
    """Construct a :class:`UserService` bound to the request's session."""

    return UserService(session)


async def get_learning_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> LearningService:
    """Construct a :class:`LearningService` bound to the request's session.

    The service defaults to a fully offline, deterministic stack (stub LLM), so
    no external service is required to serve a request.
    """

    return LearningService(session)


async def get_dashboard_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> DashboardService:
    """Construct a :class:`DashboardService` bound to the request's session.

    The service resolves the parent's children and reads the progress/session
    aggregates read-only, so it needs only the request-scoped session.
    """

    return DashboardService(session)


async def require_parent_id(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)
    ],
    settings: Annotated[Settings, Depends(get_settings_dep)],
) -> UUID:
    """Return the authenticated parent id, or raise ``401`` (Req 1.3).

    Enforces parent authentication on every parent-scoped endpoint: the
    ``Authorization: Bearer <token>`` header must be present and carry a valid,
    unexpired token whose subject is a parent id. A missing header, a wrong
    scheme, an invalid/expired token, or a malformed subject all resolve to a
    single ``401`` so a caller cannot distinguish the failure modes.
    """

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        return decode_access_token(credentials.credentials, settings)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


# Convenience aliases so router signatures stay readable.
CurrentParentId = Annotated[UUID, Depends(require_parent_id)]
UserServiceDep = Annotated[UserService, Depends(get_user_service)]
LearningServiceDep = Annotated[LearningService, Depends(get_learning_service)]
DashboardServiceDep = Annotated[DashboardService, Depends(get_dashboard_service)]


__all__ = [
    "get_db_session",
    "get_settings_dep",
    "get_user_service",
    "get_learning_service",
    "get_dashboard_service",
    "require_parent_id",
    "CurrentParentId",
    "UserServiceDep",
    "LearningServiceDep",
    "DashboardServiceDep",
]
