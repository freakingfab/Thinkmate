"""User Service — parent authentication (Req 1).

Implements the ``register_parent`` and ``authenticate_parent`` half of the
design's ``UserService`` contract. Child-profile management arrives in task 10.2.

Layering:

* Crypto (hashing, token issuance) lives in :mod:`security`.
* Persistence lives in :mod:`repository`.
* This service owns *policy*: reject duplicate emails (Req 1.2), verify
  credentials (Req 1.3/1.4), and only ever return the hash-free
  :class:`ParentAccount` / :class:`AuthToken` models (Req 1.5).
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.domain.dto import CreateChildProfileRequest, RegisterParentRequest
from app.domain.models.child import ChildProfile

from .child_repository import ChildRepository
from .errors import (
    ChildProfileNotFoundError,
    DuplicateEmailError,
    InvalidCredentialsError,
)
from .models import AuthToken, ChildSession, ParentAccount
from .repository import UserRepository
from .security import (
    create_access_token,
    create_child_session_token,
    hash_password,
    verify_password,
)


class UserService:
    """Parent authentication and (later) child profile management.

    Takes an :class:`AsyncSession`; the repository is constructed internally so
    callers only supply a session. ``settings`` is injectable for tests but
    defaults to the process settings.
    """

    def __init__(
        self,
        session: AsyncSession,
        *,
        settings: Settings | None = None,
        repository: UserRepository | None = None,
        child_repository: ChildRepository | None = None,
    ) -> None:
        self._session = session
        self._settings = settings or get_settings()
        self._repo = repository or UserRepository(session)
        self._child_repo = child_repository or ChildRepository(session)

    async def register_parent(self, request: RegisterParentRequest) -> ParentAccount:
        """Create a parent account with a hashed password (Req 1.1, 1.2, 1.5).

        Rejects an email that already belongs to an account with
        :class:`DuplicateEmailError` (Req 1.2). On success the password is stored
        only as a bcrypt hash and the returned :class:`ParentAccount` has no
        field capable of carrying that hash (Req 1.5).
        """

        existing = await self._repo.get_by_email(request.email)
        if existing is not None:
            raise DuplicateEmailError(request.email)

        password_hash = hash_password(request.password)
        row = await self._repo.create(email=request.email, password_hash=password_hash)
        await self._session.commit()

        return ParentAccount(id=row.id, email=row.email, created_at=row.created_at)

    async def authenticate_parent(self, email: str, password: str) -> AuthToken:
        """Verify credentials and issue a scoped bearer token (Req 1.3, 1.4).

        Raises :class:`InvalidCredentialsError` when the email is unknown or the
        password does not match (Req 1.4). The verification runs even for an
        unknown email path only after a lookup; the error message is identical
        in both cases so accounts cannot be enumerated.
        """

        row = await self._repo.get_by_email(email)
        if row is None or not verify_password(password, row.password_hash):
            raise InvalidCredentialsError()

        token, expires_at = create_access_token(row.id, self._settings)
        return AuthToken(access_token=token, expires_at=expires_at, parent_id=row.id)

    async def create_child_profile(
        self, parent_id: UUID, request: CreateChildProfileRequest
    ) -> ChildProfile:
        """Create a child profile scoped to ``parent_id`` (Req 2.1, 2.4).

        The age window (Req 2.2) and subject allowlist (Req 2.3) are already
        enforced at the boundary by :class:`CreateChildProfileRequest`, so an
        invalid request never reaches this method — it surfaces as a Pydantic
        ``ValidationError`` when the request is constructed. Only the four
        minimal, non-PII fields are persisted (Req 2.4), and the returned
        :class:`ChildProfile` carries exactly those fields plus its ids.
        """

        row = await self._child_repo.create(
            parent_id=parent_id,
            nickname=request.nickname,
            age=request.age,
            grade=request.grade,
            preferred_subjects=request.preferred_subjects,
        )
        await self._session.commit()

        return self._to_profile(row)

    async def list_child_profiles(self, parent_id: UUID) -> list[ChildProfile]:
        """Return only the child profiles owned by ``parent_id`` (Req 2.5).

        Scoping happens in the repository query, so this can never return a
        child belonging to a different parent.
        """

        rows = await self._child_repo.list_by_parent(parent_id)
        return [self._to_profile(row) for row in rows]

    async def select_child_profile(
        self, parent_id: UUID, child_id: UUID
    ) -> ChildSession:
        """Start a child session for a profile owned by ``parent_id`` (Req 2.6).

        Selecting a profile is the child's "login" — no child password is
        involved (Req 2.6). The child is looked up *scoped to the parent*; if it
        does not exist or belongs to another parent, this raises
        :class:`ChildProfileNotFoundError` so a parent can never open a session
        on another parent's child (Req 2.6, 2.7).

        The returned :class:`ChildSession` is minimal and free of parent
        credentials/PII (Req 2.7): just the child id, nickname, owning parent id,
        and a signed session token bound to both the child and the verified
        parent.
        """

        row = await self._child_repo.get_by_id_scoped_to_parent(
            parent_id=parent_id, child_id=child_id
        )
        if row is None:
            raise ChildProfileNotFoundError(child_id)

        token, expires_at = create_child_session_token(
            row.id, parent_id, self._settings
        )
        return ChildSession(
            child_id=row.id,
            parent_id=parent_id,
            nickname=row.nickname,
            session_token=token,
            expires_at=expires_at,
        )

    @staticmethod
    def _to_profile(row) -> ChildProfile:
        """Project a ``children`` row onto the safe :class:`ChildProfile` model.

        Only the minimal, non-PII fields are copied across (Req 2.4).
        """

        return ChildProfile(
            id=row.id,
            parent_id=row.parent_id,
            nickname=row.nickname,
            age=row.age,
            grade=row.grade,
            preferred_subjects=list(row.preferred_subjects),
        )


__all__ = ["UserService"]
