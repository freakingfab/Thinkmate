"""``learning_sessions`` table — one problem-solving loop per row.

A session is scoped to a child (``ON DELETE CASCADE``) and points at the problem
being solved. Enum-valued columns (``mode``, ``final_result``) store their wire
string values; ``current_hint_level`` stores the :class:`HintLevel` integer
(0..4). Attempts and hints belong to the session and are removed with it.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, SmallInteger, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums import HintLevel, SessionResult
from app.infrastructure.db.base import Base, GUID, timestamptz

if TYPE_CHECKING:
    from app.infrastructure.db.models.attempt import AttemptRow
    from app.infrastructure.db.models.child import ChildRow
    from app.infrastructure.db.models.hint import HintRow
    from app.infrastructure.db.models.problem import ProblemRow


class LearningSessionRow(Base):
    """A single learning session row owning attempts and hints."""

    __tablename__ = "learning_sessions"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    child_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("children.id", ondelete="CASCADE"), nullable=False
    )
    mode: Mapped[str] = mapped_column(Text, nullable=False)
    subject: Mapped[str] = mapped_column(Text, nullable=False)
    topic: Mapped[str] = mapped_column(Text, nullable=False)
    skill: Mapped[str] = mapped_column(Text, nullable=False)
    problem_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID, ForeignKey("problems.id"), nullable=True
    )
    expected_answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    hints_used: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, server_default=text("0")
    )
    current_hint_level: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, server_default=text(str(int(HintLevel.H0_ENCOURAGE)))
    )
    consecutive_failures: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, server_default=text("0")
    )
    final_result: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text(f"'{SessionResult.IN_PROGRESS.value}'")
    )
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, server_default=text("1")
    )
    started_at: Mapped[datetime] = mapped_column(
        timestamptz(), nullable=False, server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(timestamptz(), nullable=True)

    child: Mapped["ChildRow"] = relationship(back_populates="sessions")
    problem: Mapped["ProblemRow | None"] = relationship(back_populates="sessions")
    attempts: Mapped[list["AttemptRow"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="AttemptRow.attempt_number",
    )
    hints: Mapped[list["HintRow"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


__all__ = ["LearningSessionRow"]
