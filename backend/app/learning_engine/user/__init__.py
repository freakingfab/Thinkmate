"""User domain of the Learning Engine.

Responsibility: parent account authentication, child profile management (with
strict data minimization — only nickname, age, grade, preferred subjects), and
authorization that scopes every child session to a verified parent account.

Public API:

* :class:`UserService` — implements the ``UserService`` contract: parent
  registration/authentication (task 10.1) and child-profile management —
  ``create_child_profile`` / ``list_child_profiles`` / ``select_child_profile``
  (task 10.2).
* :class:`ParentAccount` / :class:`AuthToken` — hash-free response models
  (password hashes are never exposed — Req 1.5).
* :class:`ChildSession` — the child's profile-selection context, scoped to the
  verified parent account and free of parent credentials/PII (Req 2.6, 2.7).
* :class:`UserRepository` / :class:`ChildRepository` — persistence for the
  ``users`` and ``children`` tables; child reads are always parent-scoped.
* :class:`DuplicateEmailError` / :class:`InvalidCredentialsError` /
  :class:`ChildProfileNotFoundError` — domain errors for duplicate registration
  (Req 1.2), failed login (Req 1.4), and access to a child outside the parent's
  scope (Req 2.6, 2.7).
"""

from .child_repository import ChildRepository
from .errors import (
    ChildProfileNotFoundError,
    DuplicateEmailError,
    InvalidCredentialsError,
    UserServiceError,
)
from .models import AuthToken, ChildSession, ParentAccount
from .repository import UserRepository
from .service import UserService

__all__ = [
    "UserService",
    "UserRepository",
    "ChildRepository",
    "ParentAccount",
    "AuthToken",
    "ChildSession",
    "UserServiceError",
    "DuplicateEmailError",
    "InvalidCredentialsError",
    "ChildProfileNotFoundError",
]
