"""``children`` table — minimal child profiles scoped to a parent.

Data minimization is a P0 safety rule (Req 2.4): only nickname, age, grade, and
preferred subjects are stored — never child email, phone, address, or last name.
``age`` is constrained to 8..12 inclusive by a CHECK constraint that maps to the
design's ``CHECK (age BETWEEN 8 AND 12)``.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, SmallInteger, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.constants import MAX_CHILD_AGE, MIN_CHILD_AGE
from app.infrastructure.db.base import Base, GUID, string_array, timestamptz

if TYPE_CHECKING:
    from app.infrastructure.db.models.achievement import AchievementRow
    from app.infrastructure.db.models.progress import ProgressRow
    from app.infrastructure.db.models.session import LearningSessionRow
    from app.infrastructure.db.models.user import UserRow


class ChildRow(Base):
    """A child profile row, always scoped to a parent ``users`` row."""

    __tablename__ = "children"
    __table_args__ = (
        CheckConstraint(
            f"age BETWEEN {MIN_CHILD_AGE} AND {MAX_CHILD_AGE}",
            name="ck_children_age_range",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    parent_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    nickname: Mapped[str] = mapped_column(Text, nullable=False)
    age: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    grade: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    preferred_subjects: Mapped[list[str]] = mapped_column(
        string_array(),
        nullable=False,
        default=list,
        server_default=text("'{}'"),
    )
    created_at: Mapped[datetime] = mapped_column(
        timestamptz(), nullable=False, server_default=func.now()
    )

    parent: Mapped["UserRow"] = relationship(back_populates="children")
    sessions: Mapped[list["LearningSessionRow"]] = relationship(
        back_populates="child",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    progress: Mapped[list["ProgressRow"]] = relationship(
        back_populates="child",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    achievements: Mapped[list["AchievementRow"]] = relationship(
        back_populates="child",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


__all__ = ["ChildRow"]
