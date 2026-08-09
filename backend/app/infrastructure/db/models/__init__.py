"""ORM table models, one cohesive module per aggregate.

Importing this package imports every model module, which is what registers each
table on ``Base.metadata`` and resolves the string-based relationship forward
references. Anything that needs the full schema (Alembic ``target_metadata``,
``create_all`` in tests) should import from here so no table is missed.

Module grouping:

* :mod:`user` — ``users`` (parent accounts)
* :mod:`child` — ``children``
* :mod:`taxonomy` — ``subjects``, ``topics``, ``skills`` (content hierarchy)
* :mod:`problem` — ``problems``
* :mod:`session` — ``learning_sessions``
* :mod:`attempt` — ``attempts``
* :mod:`hint` — ``hints``
* :mod:`progress` — ``progress``
* :mod:`achievement` — ``achievements``
"""

from app.infrastructure.db.base import Base
from app.infrastructure.db.models.achievement import AchievementRow
from app.infrastructure.db.models.attempt import AttemptRow
from app.infrastructure.db.models.child import ChildRow
from app.infrastructure.db.models.hint import HintRow
from app.infrastructure.db.models.problem import ProblemRow
from app.infrastructure.db.models.progress import ProgressRow
from app.infrastructure.db.models.session import LearningSessionRow
from app.infrastructure.db.models.taxonomy import SkillRow, SubjectRow, TopicRow
from app.infrastructure.db.models.user import UserRow

__all__ = [
    "Base",
    "UserRow",
    "ChildRow",
    "SubjectRow",
    "TopicRow",
    "SkillRow",
    "ProblemRow",
    "LearningSessionRow",
    "AttemptRow",
    "HintRow",
    "ProgressRow",
    "AchievementRow",
]
