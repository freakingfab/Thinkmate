"""``problems`` table — the unit of work a child attempts.

``kind`` stores the :class:`app.domain.enums.ProblemKind` wire value
(``MathNumeric`` | ``MultipleChoice`` | ``Structured`` | ``OpenEnded``) as TEXT,
matching the design schema. ``choices`` is a ``TEXT[]`` for MultipleChoice
problems (JSON on SQLite). ``canonical_answer`` is nullable because OpenEnded
problems have no single canonical answer.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, SmallInteger, Text
from sqlalchemy import text as sa_text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.db.base import Base, GUID, string_array

if TYPE_CHECKING:
    from app.infrastructure.db.models.session import LearningSessionRow
    from app.infrastructure.db.models.taxonomy import SkillRow


class ProblemRow(Base):
    """A single problem row referencing the skill it exercises."""

    __tablename__ = "problems"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    skill_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID, ForeignKey("skills.id"), nullable=True
    )
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    canonical_answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    choices: Mapped[list[str] | None] = mapped_column(string_array(), nullable=True)
    difficulty: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, server_default=sa_text("1")
    )

    skill: Mapped["SkillRow | None"] = relationship(back_populates="problems")
    sessions: Mapped[list["LearningSessionRow"]] = relationship(back_populates="problem")


__all__ = ["ProblemRow"]
