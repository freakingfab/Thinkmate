"""Repositories translating between ORM rows and domain models.

Each repository is a thin, focused data-access object that takes an
:class:`~sqlalchemy.ext.asyncio.AsyncSession` and issues the reads/writes for one
aggregate, keeping the Learning Service free of raw SQL and ORM handling. Mapping
between ORM rows and Pydantic domain models lives in
:mod:`app.infrastructure.db.mappers`, isolated from query logic.

Transaction convention (consistent across the Learning Engine): repositories
**flush** so generated ids are readable, but never **commit** — the calling
service owns the transaction boundary. This is what lets the Attempt Handling
Orchestration persist an attempt, its hint, and the ``hints_used`` increment in a
single transaction (Req 10.2).

* :class:`SessionRepository` — create/load/update sessions and the atomic
  attempt+hint+``hints_used`` operation.
* :class:`AttemptRepository` — gap-free, strictly-increasing attempt numbering
  (Req 10.1).
* :class:`HintRepository` — persist served hints.
* :class:`ProblemRepository` — idempotently ensure a selected problem exists as a
  row so a session can reference it.
* :class:`ProgressRepository` — upsert per-child, per-topic outcome counters.
* :class:`DashboardRepository` — read-only aggregate queries (progress rows +
  recent sessions) backing the parent dashboard (Req 12.1, 12.2).
"""

from app.infrastructure.db.repositories.attempt_repository import AttemptRepository
from app.infrastructure.db.repositories.dashboard_repository import (
    DashboardRepository,
    RecentSessionRow,
    TopicSubject,
)
from app.infrastructure.db.repositories.hint_repository import HintRepository
from app.infrastructure.db.repositories.problem_repository import ProblemRepository
from app.infrastructure.db.repositories.progress_repository import ProgressRepository
from app.infrastructure.db.repositories.session_repository import (
    PersistedAttempt,
    SessionRepository,
)

__all__ = [
    "SessionRepository",
    "PersistedAttempt",
    "AttemptRepository",
    "HintRepository",
    "ProblemRepository",
    "ProgressRepository",
    "DashboardRepository",
    "RecentSessionRow",
    "TopicSubject",
]
