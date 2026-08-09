"""Content taxonomy tables — ``subjects``, ``topics``, ``skills``.

These three small, tightly-related tables form the content hierarchy a problem
hangs off of: a subject has many topics, a topic has many skills, and a
:class:`ProblemRow` references a skill. They are grouped in one module because
they are only ever meaningful together.

Per the design SQL, the taxonomy foreign keys are plain references (no explicit
``ON DELETE`` action) — content is seeded/curated, not cascaded from user data.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.db.base import Base, GUID

if TYPE_CHECKING:
    from app.infrastructure.db.models.problem import ProblemRow


class SubjectRow(Base):
    """A top-level subject (e.g. Mathematics, Science, Logic)."""

    __tablename__ = "subjects"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(Text, unique=True, nullable=False)

    topics: Mapped[list["TopicRow"]] = relationship(back_populates="subject")


class TopicRow(Base):
    """A topic within a subject."""

    __tablename__ = "topics"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    subject_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID, ForeignKey("subjects.id"), nullable=True
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)

    subject: Mapped["SubjectRow | None"] = relationship(back_populates="topics")
    skills: Mapped[list["SkillRow"]] = relationship(back_populates="topic")


class SkillRow(Base):
    """A skill within a topic; problems reference a skill."""

    __tablename__ = "skills"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    topic_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID, ForeignKey("topics.id"), nullable=True
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)

    topic: Mapped["TopicRow | None"] = relationship(back_populates="skills")
    problems: Mapped[list["ProblemRow"]] = relationship(back_populates="skill")


__all__ = ["SubjectRow", "TopicRow", "SkillRow"]
