"""Learning domain of the Learning Engine.

Responsibility: orchestrate the core learning loop — create sessions, record
attempts, coordinate evaluation and hint selection in the correct order, derive
session results, and update progress. Persists attempts, hints, and progress
updates atomically.

Modules:

* ``service`` — the :class:`LearningService` implementing the design's contract
  (``start_session`` / ``request_next_problem`` in task 11.1; ``submit_attempt`` /
  ``submit_explanation`` in tasks 11.2 / 11.3). Solve and Challenge run through
  its shared attempt-and-hint loop.
* ``explore_service`` — the :class:`ExploreService`, the standalone Explore-mode
  entry point routing a child's question through the AI Module (guiding question
  / factual answer + context / safe escalation).
* ``problem_selector`` — the :class:`ProblemSelector` protocol and the
  :class:`SeedProblemSelector` implementation (swappable problem sourcing).
* ``seed_problems`` — the in-memory dummy problem bank used for the MVP.
* ``errors`` — Learning Service domain errors.
* ``result_derivation`` — pure ``derive_result`` for the terminal session result.
* ``progress`` — engine-level progress aggregation models and the pure
  ``compute_independent_solve_rate`` metric.
"""

from app.learning_engine.learning.errors import (
    LearningServiceError,
    ProblemUnavailableError,
    SessionNotFoundError,
)
from app.learning_engine.learning.explore_service import ExploreService
from app.learning_engine.learning.problem_selector import (
    ProblemSelector,
    SeedProblemSelector,
)
from app.learning_engine.learning.progress import (
    ChildProgress,
    TopicProgress,
    compute_independent_solve_rate,
)
from app.learning_engine.learning.result_derivation import derive_result
from app.learning_engine.learning.seed_problems import SEED_PROBLEMS, seed_problems
from app.learning_engine.learning.service import LearningService

__all__ = [
    "LearningService",
    "ExploreService",
    "ProblemSelector",
    "SeedProblemSelector",
    "SEED_PROBLEMS",
    "seed_problems",
    "LearningServiceError",
    "SessionNotFoundError",
    "ProblemUnavailableError",
    "derive_result",
    "compute_independent_solve_rate",
    "ChildProgress",
    "TopicProgress",
]
