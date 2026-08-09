"""Public response models for the User Service.

These are the *safe* shapes returned to callers. Crucially, :class:`ParentAccount`
carries no ``password_hash`` field at all — the hash exists only in the
``users`` table and in the persistence layer, and is never projected into a
response (Req 1.5). :class:`AuthToken` is the bearer token issued on a successful
login (Req 1.3).
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class ParentAccount(BaseModel):
    """A parent account as exposed to callers.

    Intentionally omits ``password_hash``: there is no field to hold it, so a
    hash can never leak through this model regardless of how it is constructed
    (Req 1.5).
    """

    id: UUID
    email: str
    created_at: datetime


class AuthToken(BaseModel):
    """A bearer token scoped to a single parent account (Req 1.3)."""

    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    parent_id: UUID


class ChildSession(BaseModel):
    """The profile-selection context a child works under (Req 2.6, 2.7).

    A child never has a password: "logging in" is selecting an existing profile,
    and the resulting session is always scoped to the *verified* parent account
    that owns the profile (``parent_id``). This model is deliberately minimal and
    child-facing:

    * It carries no parent credentials and no PII — no email, password hash, or
      last name — so nothing sensitive crosses onto the child surface (Req 2.7).
    * It carries only what the child surface needs to greet and route the child:
      the ``child_id``, the ``nickname``, and the owning ``parent_id`` that scopes
      every subsequent action.

    ``session_token`` is a signed reference bound to *both* the child and the
    verified parent, reusing the same JWT machinery as parent auth so downstream
    requests can re-establish the scope without re-querying which parent owns the
    child.
    """

    child_id: UUID
    parent_id: UUID
    nickname: str
    session_token: str
    expires_at: datetime


__all__ = ["ParentAccount", "AuthToken", "ChildSession"]
