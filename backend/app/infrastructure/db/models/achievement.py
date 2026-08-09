"""``achievements`` table — earned achievement badges per child.

Each row is one earned achievement (identified by ``code``) with the time it was
earned. Achievements are scoped to a child and removed with the child
(``ON DELETE CASCADE``).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.db.base import Base, GUID, timestamptz

if TYPE_CHECKING:
    from app.infrastructure.db.models.child import ChildRow


class AchievementRow(Base):
    """A single earned-achievement row for a child."""

    __tablename__ = "achievements"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    child_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("children.id", ondelete="CASCADE"), nullable=False
    )
    code: Mapped[str] = mapped_column(Text, nullable=False)
    earned_at: Mapped[datetime] = mapped_column(
        timestamptz(), nullable=False, server_default=func.now()
    )

    child: Mapped["ChildRow"] = relationship(back_populates="achievements")


__all__ = ["AchievementRow"]
