"""Parent authentication endpoints (Req 1).

These are the only public endpoints by necessity — a parent cannot present a
token before an account exists. Everything else in the API is parent-scoped.

* ``POST /api/parents`` — register a parent account (Req 1.1); a duplicate email
  is rejected as ``409`` via the ``DuplicateEmailError`` handler (Req 1.2).
* ``POST /api/parents/login`` — exchange credentials for a bearer token (Req
  1.3); bad credentials are rejected as ``401`` via the
  ``InvalidCredentialsError`` handler (Req 1.4).

Neither response ever carries a password hash — the service returns the
hash-free :class:`ParentAccount` / :class:`AuthToken` models (Req 1.5).
"""

from __future__ import annotations

from fastapi import APIRouter, status

from app.api.deps import UserServiceDep
from app.domain.dto import RegisterParentRequest
from app.learning_engine.user.models import AuthToken, ParentAccount

router = APIRouter(prefix="/api/parents", tags=["parents"])


class LoginRequest(RegisterParentRequest):
    """Login payload — same email/password shape as registration (Req 1.3)."""


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ParentAccount)
async def register_parent(
    request: RegisterParentRequest, users: UserServiceDep
) -> ParentAccount:
    """Register a new parent account (Req 1.1, 1.2, 1.5)."""

    return await users.register_parent(request)


@router.post("/login", response_model=AuthToken)
async def login_parent(request: LoginRequest, users: UserServiceDep) -> AuthToken:
    """Authenticate a parent and issue a scoped bearer token (Req 1.3, 1.4)."""

    return await users.authenticate_parent(request.email, request.password)


__all__ = ["router"]
