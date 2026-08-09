"""``attempts`` table — one child response per row.

The ``UNIQUE (session_id, attempt_number)`` constraint enforces the design's
strictly-increasing, gap-free numbering guarantee at the database level (Req
10.1): no two attempts in a session can share a number. ``confidence`` is stored
as REAL and is always 1.0 for deterministic evaluations (Req 10.7).
``hint_provided`` is the :class:`HintLevel` served *after* this attempt, or NULL.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, SmallInteger, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.db.base import Base, GUID, timestamptz

if TYPE_CHECKING:
    from app.infrastructure.db.models.session import LearningSessionRow


class AttemptRow(Base):
    """A single attempt row within a learning session."""

    __tablename__ = "attempts"
    __table_args__ = (
        UniqueConstraint("session_id", "attempt_number", name="uq_attempts_session_number"),
    )

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("learning_sessions.id", ondelete="CASCADE"), nullable=False
    )
    attempt_number: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    child_response: Mapped[str] = mapped_column(Text, nullable=False)
    evaluation: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    hint_provided: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        timestamptz(), nullable=False, server_default=func.now()
    )

    session: Mapped["LearningSessionRow"] = relationship(back_populates="attempts")


__all__ = ["AttemptRow"]
