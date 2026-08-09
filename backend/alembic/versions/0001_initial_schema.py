"""Initial ThinkMate schema — all 11 tables.

Creates the full schema from the design's "Database Schema (PostgreSQL)"
section: users, children, subjects, topics, skills, problems,
learning_sessions, attempts, hints, progress, achievements — with the
``CHECK (age BETWEEN 8 AND 12)`` constraint, all foreign keys (``ON DELETE
CASCADE`` for user-owned data), and the ``UNIQUE (session_id, attempt_number)``
and ``UNIQUE (child_id, topic)`` constraints.

The migration is authored against the project's cross-dialect column types
(:data:`GUID`, :func:`timestamptz`, :func:`string_array` from
``app.infrastructure.db.base``) so the same migration runs on both SQLite
(local/dummy) and PostgreSQL (production): UUIDs render as native ``UUID`` on
Postgres and ``CHAR(32)`` on SQLite, timestamps as ``TIMESTAMPTZ``, and arrays
as ``TEXT[]`` (JSON on SQLite).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2024-01-01 00:00:00

Requirements: 2.4 (child age 8–12 + data minimization), 10.1 (gap-free,
strictly-increasing attempt_number via UNIQUE(session_id, attempt_number)).
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op
from app.domain.constants import MAX_CHILD_AGE, MIN_CHILD_AGE
from app.infrastructure.db.base import GUID, string_array, timestamptz

# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all tables, checks, foreign keys, and unique constraints."""
    op.create_table(
        "users",
        sa.Column("id", GUID, primary_key=True, nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            timestamptz(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )

    op.create_table(
        "children",
        sa.Column("id", GUID, primary_key=True, nullable=False),
        sa.Column("parent_id", GUID, nullable=False),
        sa.Column("nickname", sa.Text(), nullable=False),
        sa.Column("age", sa.SmallInteger(), nullable=False),
        sa.Column("grade", sa.SmallInteger(), nullable=False),
        sa.Column(
            "preferred_subjects",
            string_array(),
            server_default=sa.text("'{}'"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            timestamptz(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            f"age BETWEEN {MIN_CHILD_AGE} AND {MAX_CHILD_AGE}",
            name="ck_children_age_range",
        ),
        sa.ForeignKeyConstraint(
            ["parent_id"],
            ["users.id"],
            name="fk_children_parent_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_children"),
    )

    op.create_table(
        "subjects",
        sa.Column("id", GUID, primary_key=True, nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_subjects"),
        sa.UniqueConstraint("name", name="uq_subjects_name"),
    )

    op.create_table(
        "topics",
        sa.Column("id", GUID, primary_key=True, nullable=False),
        sa.Column("subject_id", GUID, nullable=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["subject_id"],
            ["subjects.id"],
            name="fk_topics_subject_id_subjects",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_topics"),
    )

    op.create_table(
        "skills",
        sa.Column("id", GUID, primary_key=True, nullable=False),
        sa.Column("topic_id", GUID, nullable=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["topic_id"],
            ["topics.id"],
            name="fk_skills_topic_id_topics",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_skills"),
    )

    op.create_table(
        "problems",
        sa.Column("id", GUID, primary_key=True, nullable=False),
        sa.Column("skill_id", GUID, nullable=True),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("canonical_answer", sa.Text(), nullable=True),
        sa.Column("choices", string_array(), nullable=True),
        sa.Column(
            "difficulty",
            sa.SmallInteger(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["skill_id"],
            ["skills.id"],
            name="fk_problems_skill_id_skills",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_problems"),
    )

    op.create_table(
        "learning_sessions",
        sa.Column("id", GUID, primary_key=True, nullable=False),
        sa.Column("child_id", GUID, nullable=False),
        sa.Column("mode", sa.Text(), nullable=False),
        sa.Column("subject", sa.Text(), nullable=False),
        sa.Column("topic", sa.Text(), nullable=False),
        sa.Column("skill", sa.Text(), nullable=False),
        sa.Column("problem_id", GUID, nullable=True),
        sa.Column("expected_answer", sa.Text(), nullable=True),
        sa.Column(
            "hints_used",
            sa.SmallInteger(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "current_hint_level",
            sa.SmallInteger(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "consecutive_failures",
            sa.SmallInteger(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "final_result",
            sa.Text(),
            server_default=sa.text("'InProgress'"),
            nullable=False,
        ),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column(
            "difficulty",
            sa.SmallInteger(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.Column(
            "started_at",
            timestamptz(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("completed_at", timestamptz(), nullable=True),
        sa.ForeignKeyConstraint(
            ["child_id"],
            ["children.id"],
            name="fk_learning_sessions_child_id_children",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["problem_id"],
            ["problems.id"],
            name="fk_learning_sessions_problem_id_problems",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_learning_sessions"),
    )

    op.create_table(
        "attempts",
        sa.Column("id", GUID, primary_key=True, nullable=False),
        sa.Column("session_id", GUID, nullable=False),
        sa.Column("attempt_number", sa.SmallInteger(), nullable=False),
        sa.Column("child_response", sa.Text(), nullable=False),
        sa.Column("evaluation", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("hint_provided", sa.SmallInteger(), nullable=True),
        sa.Column(
            "created_at",
            timestamptz(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["learning_sessions.id"],
            name="fk_attempts_session_id_learning_sessions",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_attempts"),
        sa.UniqueConstraint(
            "session_id", "attempt_number", name="uq_attempts_session_number"
        ),
    )

    op.create_table(
        "hints",
        sa.Column("id", GUID, primary_key=True, nullable=False),
        sa.Column("session_id", GUID, nullable=False),
        sa.Column("level", sa.SmallInteger(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            timestamptz(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["learning_sessions.id"],
            name="fk_hints_session_id_learning_sessions",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_hints"),
    )

    op.create_table(
        "progress",
        sa.Column("id", GUID, primary_key=True, nullable=False),
        sa.Column("child_id", GUID, nullable=False),
        sa.Column("topic", sa.Text(), nullable=False),
        sa.Column(
            "solved_independent",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "solved_with_hints",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "needed_solution",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "explanation_success",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            timestamptz(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["child_id"],
            ["children.id"],
            name="fk_progress_child_id_children",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_progress"),
        sa.UniqueConstraint("child_id", "topic", name="uq_progress_child_topic"),
    )

    op.create_table(
        "achievements",
        sa.Column("id", GUID, primary_key=True, nullable=False),
        sa.Column("child_id", GUID, nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column(
            "earned_at",
            timestamptz(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["child_id"],
            ["children.id"],
            name="fk_achievements_child_id_children",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_achievements"),
    )


def downgrade() -> None:
    """Drop all tables in reverse dependency order."""
    op.drop_table("achievements")
    op.drop_table("progress")
    op.drop_table("hints")
    op.drop_table("attempts")
    op.drop_table("learning_sessions")
    op.drop_table("problems")
    op.drop_table("skills")
    op.drop_table("topics")
    op.drop_table("subjects")
    op.drop_table("children")
    op.drop_table("users")
