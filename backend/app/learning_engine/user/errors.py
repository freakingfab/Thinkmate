"""Domain errors raised by the User Service.

These are transport-agnostic: the service layer raises them on invalid input or
authentication failure, and the API layer (a later task) maps them onto HTTP
responses. Keeping them small and specific lets callers distinguish a duplicate
registration (Req 1.2) from a bad login (Req 1.4) without string matching.
"""

from __future__ import annotations


class UserServiceError(Exception):
    """Base class for all User Service domain errors."""


class DuplicateEmailError(UserServiceError):
    """Raised when registering an email that already belongs to a parent (Req 1.2)."""

    def __init__(self, email: str) -> None:
        self.email = email
        super().__init__(f"An account with email '{email}' already exists.")


class InvalidCredentialsError(UserServiceError):
    """Raised when login credentials do not match a stored account (Req 1.4).

    The message is deliberately generic (it never says whether the email or the
    password was wrong) so it cannot be used to enumerate registered accounts.
    """

    def __init__(self) -> None:
        super().__init__("Invalid email or password.")


class ChildProfileNotFoundError(UserServiceError):
    """Raised when a child profile is not accessible to the requesting parent.

    Used to enforce parent scoping when selecting a profile (Req 2.6, 2.7): a
    child that does not exist *and* a child that belongs to a different parent
    are treated identically, so one parent cannot probe for another parent's
    children by id. The caller (API layer) maps this to an authorization error.
    """

    def __init__(self, child_id: object) -> None:
        self.child_id = child_id
        super().__init__(f"No child profile '{child_id}' exists for this parent.")


__all__ = [
    "UserServiceError",
    "DuplicateEmailError",
    "InvalidCredentialsError",
    "ChildProfileNotFoundError",
]
