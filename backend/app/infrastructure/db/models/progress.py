"""``progress`` table — per-child, per-topic learning counters.

The ``UNIQUE (child_id, topic)`` constraint guarantees a single progress row per
child/topic pair (Req 11.4), which the repository upserts into. The four counters
(solved-independent, solved-with-hints, needed-solution, explanation-success)
feed the Independent_Solve_Rate and the parent dashboard.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, Text, UniqueConstraint, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.db.base import Base, GUID, timestamptz

if TYPE_CHECKING:
    from app.infrastructure.db.models.child import ChildRow


class ProgressRow(Base):
    """Aggregated per-topic outcome counters for one child."""

    __tablename__ = "progress"
    __table_args__ = (
        UniqueConstraint("child_id", "topic", name="uq_progress_child_topic"),
    )

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    child_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("children.id", ondelete="CASCADE"), nullable=False
    )
    topic: Mapped[str] = mapped_column(Text, nullable=False)
    solved_independent: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    solved_with_hints: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    needed_solution: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    explanation_success: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    updated_at: Mapped[datetime] = mapped_column(
        timestamptz(), nullable=False, server_default=func.now()
    )

    child: Mapped["ChildRow"] = relationship(back_populates="progress")


__all__ = ["ProgressRow"]
