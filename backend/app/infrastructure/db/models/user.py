"""``users`` table — parent accounts only.

Children never have rows here; a child is a :class:`ChildRow` scoped to a parent.
Passwords are stored only as hashes (Req 1), and the hash is never exposed in
API responses (that projection is handled by the domain/DTO layer, not the ORM).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.db.base import Base, GUID, timestamptz

if TYPE_CHECKING:
    from app.infrastructure.db.models.child import ChildRow


class UserRow(Base):
    """A parent account row."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        timestamptz(), nullable=False, server_default=func.now()
    )

    # A parent's children are removed with the parent (ON DELETE CASCADE).
    children: Mapped[list["ChildRow"]] = relationship(
        back_populates="parent",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


__all__ = ["UserRow"]
