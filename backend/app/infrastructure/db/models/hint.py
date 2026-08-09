"""``hints`` table — one served hint per row.

Each row records the :class:`HintLevel` (0..4) and the validated hint text shown
to the child. Hints are scoped to a session and removed with it
(``ON DELETE CASCADE``). Exactly one hint is persisted per non-correct attempt in
the same transaction as the attempt (Req 10.2), enforced by the repository layer.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, SmallInteger, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.db.base import Base, GUID, timestamptz

if TYPE_CHECKING:
    from app.infrastructure.db.models.session import LearningSessionRow


class HintRow(Base):
    """A single served-hint row within a learning session."""

    __tablename__ = "hints"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("learning_sessions.id", ondelete="CASCADE"), nullable=False
    )
    level: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        timestamptz(), nullable=False, server_default=func.now()
    )

    session: Mapped["LearningSessionRow"] = relationship(back_populates="hints")


__all__ = ["HintRow"]
