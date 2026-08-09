"""Persisted / API-facing Pydantic domain models for ThinkMate.

Split by aggregate so each module stays focused on one concept:

* :mod:`child` — :class:`ChildProfile`
* :mod:`problem` — :class:`Problem`, :class:`HintTemplate`
* :mod:`attempt` — :class:`Attempt`
* :mod:`session` — :class:`LearningSession`

Import from this package (``app.domain.models``) rather than the submodules so
callers depend on a stable public surface.
"""

from app.domain.models.attempt import Attempt
from app.domain.models.child import ChildProfile
from app.domain.models.problem import HintTemplate, Problem
from app.domain.models.session import LearningSession

__all__ = [
    "ChildProfile",
    "Problem",
    "HintTemplate",
    "Attempt",
    "LearningSession",
]
