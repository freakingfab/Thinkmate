"""Cryptographic primitives for parent authentication.

Deliberately separate from the service logic so the pedagogical/orchestration
code never touches hashing or JWT details directly. Two concerns live here:

* **Password hashing** (bcrypt) — one-way hashing on registration and
  constant-time verification on login (Req 1.1, 1.5).
* **Token issuance/decoding** (python-jose) — signed, expiring bearer tokens
  scoped to a parent account (Req 1.3), signed with the local ``jwt_secret``
  from :class:`app.config.Settings`.

Hashing goes straight to the ``bcrypt`` library (passlib 1.7.4's backend probe
is incompatible with bcrypt 5.x), keeping the crypto surface small and stable.
Nothing here reads the database or raises domain errors; callers in
``service.py`` decide what a ``False`` verification or an invalid token means.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

import bcrypt
from jose import JWTError, jwt

from app.config import Settings

_JWT_ALGORITHM = "HS256"

# bcrypt hashes only the first 72 bytes of input. We encode to UTF-8 and truncate
# to that boundary so overlong passwords hash deterministically instead of
# raising (bcrypt 5.x rejects >72 bytes rather than silently truncating).
_BCRYPT_MAX_BYTES = 72


def _to_bcrypt_bytes(plaintext: str) -> bytes:
    """Encode ``plaintext`` to the <=72-byte form bcrypt operates on."""

    return plaintext.encode("utf-8")[:_BCRYPT_MAX_BYTES]


def hash_password(plaintext: str) -> str:
    """Return a bcrypt hash of ``plaintext`` suitable for storage (Req 1.1)."""

    hashed = bcrypt.hashpw(_to_bcrypt_bytes(plaintext), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plaintext: str, password_hash: str) -> bool:
    """Return ``True`` iff ``plaintext`` matches the stored ``password_hash``.

    Uses bcrypt's constant-time comparison. Returns ``False`` (rather than
    raising) on a malformed stored hash so a corrupt row is treated as a failed
    login, not a crash.
    """

    try:
        return bcrypt.checkpw(_to_bcrypt_bytes(plaintext), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(
    parent_id: UUID, settings: Settings, *, now: datetime | None = None
) -> tuple[str, datetime]:
    """Issue a signed bearer token scoped to ``parent_id`` (Req 1.3).

    Returns the encoded token and its expiry so the caller can surface the
    expiry without decoding. The ``sub`` claim carries the parent id; ``exp`` is
    derived from ``jwt_expiry_minutes``. ``now`` is injectable for deterministic
    tests.
    """

    issued_at = now or datetime.now(UTC)
    expires_at = issued_at + timedelta(minutes=settings.jwt_expiry_minutes)
    claims = {
        "sub": str(parent_id),
        "iat": int(issued_at.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(claims, settings.jwt_secret, algorithm=_JWT_ALGORITHM)
    return token, expires_at


def create_child_session_token(
    child_id: UUID,
    parent_id: UUID,
    settings: Settings,
    *,
    now: datetime | None = None,
) -> tuple[str, datetime]:
    """Issue a signed token scoping a child session to its verified parent.

    A child has no password (Req 2.6): the token *is* the child's session
    reference. It is bound to both the child (``sub``) and the owning parent
    (``parent``) so downstream requests re-establish the parent scope (Req 2.7)
    without another lookup. Carries no credentials or PII — only the two ids and
    the standard ``iat``/``exp`` claims. ``now`` is injectable for tests.
    """

    issued_at = now or datetime.now(UTC)
    expires_at = issued_at + timedelta(minutes=settings.jwt_expiry_minutes)
    claims = {
        "sub": str(child_id),
        "parent": str(parent_id),
        "iat": int(issued_at.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(claims, settings.jwt_secret, algorithm=_JWT_ALGORITHM)
    return token, expires_at


def decode_access_token(token: str, settings: Settings) -> UUID:
    """Decode a bearer token and return the parent id from its ``sub`` claim.

    Raises :class:`ValueError` if the token is malformed, expired, or its
    subject is not a valid UUID, so callers can translate that into an auth
    error.
    """

    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[_JWT_ALGORITHM])
    except JWTError as exc:  # invalid signature, expired, malformed
        raise ValueError("Invalid or expired authentication token.") from exc

    subject = payload.get("sub")
    if subject is None:
        raise ValueError("Authentication token is missing a subject claim.")
    try:
        return UUID(subject)
    except (ValueError, TypeError) as exc:
        raise ValueError("Authentication token subject is not a valid parent id.") from exc


__all__ = [
    "hash_password",
    "verify_password",
    "create_access_token",
    "create_child_session_token",
    "decode_access_token",
]
