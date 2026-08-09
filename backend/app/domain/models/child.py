"""Child profile aggregate.

A :class:`ChildProfile` deliberately stores the *minimum* data needed to
personalize learning (nickname, age, grade, preferred subjects). No child email,
phone, address, or last name is ever collected — a P0 data-minimization rule
(Req 2.4). Validators enforce the age window (Req 2.2) and subject allowlist
(Req 2.3).
"""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.domain.constants import ALLOWED_SUBJECTS, MAX_CHILD_AGE, MIN_CHILD_AGE


class ChildProfile(BaseModel):
    """A child record scoped to a parent account."""

    id: UUID
    parent_id: UUID
    nickname: str  # no full legal name required
    age: int = Field(ge=MIN_CHILD_AGE, le=MAX_CHILD_AGE)  # 8..12 inclusive
    grade: int
    preferred_subjects: list[str] = Field(default_factory=list)

    @field_validator("preferred_subjects")
    @classmethod
    def subjects_must_be_allowed(cls, v: list[str]) -> list[str]:
        """Reject any subject outside {Mathematics, Science, Logic} (Req 2.3)."""
        if not set(v).issubset(ALLOWED_SUBJECTS):
            allowed = ", ".join(sorted(ALLOWED_SUBJECTS))
            raise ValueError(f"preferred_subjects must be a subset of {{{allowed}}}")
        return v


__all__ = ["ChildProfile"]
