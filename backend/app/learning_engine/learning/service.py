"""Learning Service — orchestrates the core learning loop (design Component 2).

Implements the design's ``LearningService`` contract. This task (11.1) delivers
the two session-lifecycle entry points:

* :meth:`start_session` — create a session around a selected problem and hand
  back the fully hydrated :class:`LearningSession` with the problem text and the
  initial state (Req 3.1; the same selection path serves Challenge, Req 5.1).
* :meth:`request_next_problem` — after a completed session, select a
  same-or-harder problem (Req 9.1) and start a fresh session whose
  ``current_hint_level`` is H0 and whose ``consecutive_failures`` is 0 (Req 9.2).

The attempt/explanation methods (``submit_attempt``, ``submit_explanation``) are
delivered in tasks 11.2 / 11.3 and are present here only as declared stubs so the
contract surface is complete and callers see an explicit "not yet implemented".

Layering and transactions:

* Problem *sourcing* is delegated to a :class:`ProblemSelector` (seed data now,
  swappable later); the service never hard-codes the problem bank.
* Persistence goes through :class:`SessionRepository` / :class:`ProblemRepository`,
  which flush but do not commit — this service owns the transaction boundary and
  commits once per public operation, consistent with the User Service.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_module.explanation_eval import evaluate_explanation
from app.ai_module.hint_generation import generate_hint
from app.ai_module.llm.provider import LlmProvider
from app.ai_module.llm.stub import StubLlmProvider
from app.ai_module.open_ended_eval import AiOpenEndedEvaluator
from app.domain.dto import (
    AttemptResult,
    ExplanationResult,
    ExploreRequest,
    ExploreResponse,
    HintPayload,
    StartSessionRequest,
)
from app.domain.enums import AttemptEvaluation, SessionResult
from app.domain.models.session import LearningSession
from app.domain.value_objects import EvaluationOutcome, HintSelectionState
from app.infrastructure.db.repositories.problem_repository import ProblemRepository
from app.infrastructure.db.repositories.progress_repository import ProgressRepository
from app.infrastructure.db.repositories.session_repository import SessionRepository
from app.learning_engine.evaluation.orchestrator import EvaluationOrchestrator
from app.learning_engine.hint_engine.engine import HintEngine

from .errors import SessionNotFoundError, SessionNotInProgressError
from .explore_service import ExploreService
from .problem_selector import ProblemSelector, SeedProblemSelector
from .result_derivation import derive_result

__all__ = ["LearningService"]

# The design defines Explanation Success as "% of solved problems where the child
# provides a *reasonable* explanation". We therefore record an explanation-success
# outcome only when the AI Module's understanding score clears this threshold — a
# score at or above it counts as a "reasonable explanation". A safe-fallback
# evaluation (score 0.0) never clears the bar, so a graceful AI degradation is not
# miscounted as demonstrated understanding.
_EXPLANATION_SUCCESS_THRESHOLD: float = 0.5


class LearningService:
    """Orchestrates session creation, attempts, and next-problem progression.

    Takes an :class:`AsyncSession`; the repositories and the problem selector are
    constructed internally so callers only supply a session, but each is
    injectable for tests (e.g. a stub selector or an in-memory seed subset).
    """

    def __init__(
        self,
        session: AsyncSession,
        *,
        session_repository: SessionRepository | None = None,
        problem_repository: ProblemRepository | None = None,
        progress_repository: ProgressRepository | None = None,
        problem_selector: ProblemSelector | None = None,
        llm_provider: LlmProvider | None = None,
        evaluation_orchestrator: EvaluationOrchestrator | None = None,
        hint_engine: HintEngine | None = None,
        explore_service: ExploreService | None = None,
    ) -> None:
        self._session = session
        self._sessions = session_repository or SessionRepository(session)
        self._problems = problem_repository or ProblemRepository(session)
        self._progress = progress_repository or ProgressRepository(session)
        self._selector = problem_selector or SeedProblemSelector()

        # Attempt-handling collaborators. Everything defaults to a fully offline,
        # deterministic stack (stub LLM), so the service runs out of the box
        # against SQLite with no external services. The open-ended grading path
        # is wired through the AI Module's evaluator so open-ended attempts are
        # graded by the (stub) LLM rather than falling straight to UNCLEAR.
        self._llm = llm_provider or StubLlmProvider()
        self._orchestrator = evaluation_orchestrator or EvaluationOrchestrator(
            open_ended_evaluator=AiOpenEndedEvaluator(self._llm)
        )
        self._hints = hint_engine or HintEngine()

        # Explore mode is orchestrated by a dedicated, persistence-free service so
        # the Solve/Challenge attempt-and-hint loop above stays isolated from the
        # question-answer flow. It shares this service's LLM provider by default.
        self._explore = explore_service or ExploreService(llm_provider=self._llm)

    async def start_session(self, request: StartSessionRequest) -> LearningSession:
        """Create a session around a selected problem and return it (Req 3.1).

        Selects a starting problem for the requested (subject, topic, skill),
        ensures the problem exists as a row so the session can reference it,
        creates the ``InProgress`` session — whose counters default to
        ``current_hint_level = H0`` and ``consecutive_failures = 0`` — commits,
        and returns the hydrated :class:`LearningSession` carrying the problem
        text and initial state.

        Solve and Challenge share this selection path and the same downstream
        attempt-and-hint loop (:meth:`submit_attempt`); the ``mode`` is recorded on
        the session but does not change the loop. Challenge simply presents the
        system-selected problem proactively, without waiting for a child-supplied
        question (Req 5.1, 5.2). Explore does *not* use this path at all — it has
        no problem to grade and is handled by :meth:`explore` (Req 4.x).

        :raises ProblemUnavailableError: if no problem matches the taxonomy.
        """

        problem = self._selector.select(
            subject=request.subject, topic=request.topic, skill=request.skill
        )
        await self._problems.ensure(problem)

        row = await self._sessions.create_session(
            child_id=request.child_id,
            mode=request.mode,
            subject=request.subject,
            topic=request.topic,
            skill=request.skill,
            problem_id=problem.id,
            expected_answer=problem.canonical_answer,
            difficulty=problem.difficulty,
        )
        await self._session.commit()

        session = await self._sessions.load_session(row.id)
        if session is None:  # pragma: no cover - just-created row must load
            raise SessionNotFoundError(row.id)
        return session

    async def request_next_problem(self, session_id: UUID) -> LearningSession:
        """Start a fresh session on a same-or-harder problem (Req 9.1, 9.2).

        Loads the completed session to read its taxonomy and difficulty, selects
        a next problem whose difficulty is ``>=`` the completed problem's
        difficulty (Req 9.1, preferring a *different*, gradually harder problem),
        and creates a brand-new session for the same child and mode. Because the
        new session is created fresh, it starts with ``current_hint_level`` H0
        and ``consecutive_failures`` 0 (Req 9.2) — the "Try Again" reset.

        :raises SessionNotFoundError: if ``session_id`` is unknown.
        :raises ProblemUnavailableError: if no same-or-harder problem exists.
        """

        completed = await self._sessions.load_session(session_id)
        if completed is None:
            raise SessionNotFoundError(session_id)

        next_problem = self._selector.select_next(
            subject=completed.subject,
            topic=completed.topic,
            skill=completed.skill,
            min_difficulty=completed.difficulty,
            exclude_id=completed.problem.id,
        )
        await self._problems.ensure(next_problem)

        row = await self._sessions.create_session(
            child_id=completed.child_id,
            mode=completed.mode,
            subject=completed.subject,
            topic=completed.topic,
            skill=completed.skill,
            problem_id=next_problem.id,
            expected_answer=next_problem.canonical_answer,
            difficulty=next_problem.difficulty,
        )
        await self._session.commit()

        session = await self._sessions.load_session(row.id)
        if session is None:  # pragma: no cover - just-created row must load
            raise SessionNotFoundError(row.id)
        return session

    async def get_session(self, session_id: UUID) -> LearningSession:
        """Load and return a session, or raise if it does not exist.

        A thin read-through over the repository that raises rather than returning
        ``None`` so callers get a consistent error surface.

        :raises SessionNotFoundError: if ``session_id`` is unknown.
        """

        session = await self._sessions.load_session(session_id)
        if session is None:
            raise SessionNotFoundError(session_id)
        return session

    async def explore(self, request: ExploreRequest) -> ExploreResponse:
        """Answer an Explore-mode question via the AI Module (Req 4.1-4.4).

        Explore is the one mode where the child asks the question, so it does not
        go through the Solve/Challenge attempt-and-hint loop and creates no
        ``LearningSession``. This is a thin delegation to the dedicated
        :class:`ExploreService`, which runs intent detection + the Safety Filter
        *before* any generation (Req 4.1) and returns exactly one of:

        * a guiding question that never reveals the answer (learnable concept,
          Req 4.2);
        * a factual answer with added context (factual curiosity / Exception_3,
          Req 4.3);
        * the predefined safe escalation message with no LLM call (unsafe,
          Req 4.4).

        Kept as a delegation so callers have a single Learning Service surface,
        while all Explore logic stays isolated in :class:`ExploreService`.
        """

        return await self._explore.explore(request)

    async def submit_attempt(
        self, session_id: UUID, child_response: str
    ) -> AttemptResult:
        """Evaluate an attempt, select/serve a hint, and persist (Req 3.2-3.4).

        Implements the design's ``submit_attempt`` orchestration:

        1. Load the session and guard that it is still ``InProgress`` — a
           completed session rejects further attempts (Req 3.3).
        2. Route the attempt through the Evaluation Orchestrator, which grades
           deterministic problems in pure Python (confidence ``1.0``, Req 10.7)
           and delegates open-ended reasoning to the AI Module (falling back to
           ``UNCLEAR`` if it is unavailable, Req 16.4).
        3. On ``CORRECT`` (Exception_1, Req 6.6/13.2): derive the terminal
           result, complete the session, persist the attempt with **no** hint,
           bump the child's topic progress counter, and return ``solved=True`` so
           the caller can celebrate and request an explanation (Req 8.1).
        4. Otherwise: count the failure (``NO_ATTEMPT`` counts too, Req 6.5),
           select the progressive hint level, phrase it via the AI Module, and
           persist the attempt + hint atomically — incrementing ``hints_used`` in
           the same transaction (Req 10.2).

        :raises SessionNotFoundError: if ``session_id`` is unknown.
        :raises SessionNotInProgressError: if the session already completed.
        """

        session = await self._sessions.load_session(session_id)
        if session is None:
            raise SessionNotFoundError(session_id)
        if session.final_result is not SessionResult.IN_PROGRESS:
            raise SessionNotInProgressError(session_id, session.final_result)

        outcome = await self._orchestrator.evaluate(session.problem, child_response)

        if outcome.evaluation is AttemptEvaluation.CORRECT:
            return await self._handle_correct(session, child_response, outcome)
        return await self._handle_incorrect(session, child_response, outcome)

    async def _handle_correct(
        self,
        session: LearningSession,
        child_response: str,
        outcome: EvaluationOutcome,
    ) -> AttemptResult:
        """Complete a session on a correct attempt (Exception_1, Req 6.6/13.2).

        Persists the attempt with no hint, derives the terminal result from hint
        usage (Req 10.3), stamps ``completed_at``, records the solve on the
        child's per-topic progress counter (Req 11.4), commits the whole unit,
        and returns ``solved=True`` with no hint so the caller prompts for an
        explanation (Req 8.1).
        """

        # Persist the correct attempt with NO hint (CORRECT short-circuit).
        persisted = await self._sessions.persist_attempt_with_hint(
            session.id,
            child_response=child_response,
            evaluation=outcome.evaluation,
            confidence=outcome.confidence,
        )

        # Derive the terminal result from the (unchanged) hint usage and complete.
        session.final_result = derive_result(session)
        session.completed_at = datetime.now(UTC)
        await self._sessions.update_session_state(session)

        # Record the solve outcome on the child's per-topic progress row.
        await self._progress.upsert_result(
            session.child_id, session.topic, session.final_result
        )

        await self._session.commit()

        return AttemptResult(
            evaluation=outcome.evaluation,
            solved=True,
            attempt_number=persisted.attempt.attempt_number,
            session_result=session.final_result,
            hint=None,
        )

    async def _handle_incorrect(
        self,
        session: LearningSession,
        child_response: str,
        outcome: EvaluationOutcome,
    ) -> AttemptResult:
        """Serve a progressive hint for a non-correct attempt (Req 6.x, 10.x).

        Counts the failure (``NO_ATTEMPT`` included, Req 6.5), selects the hint
        level from immutable session state, phrases it via the AI Module (which
        falls back to deterministic templates when the LLM is unavailable,
        Req 16.4), and persists the attempt + hint atomically so ``hints_used``
        increments in the same transaction (Req 10.2).
        """

        # Track struggle. NO_ATTEMPT ("I don't know") counts toward escalation.
        session.consecutive_failures += 1

        state = HintSelectionState(
            current_level=session.current_hint_level,
            attempt_count=len(session.attempts),
            last_answer=child_response,
            consecutive_failures=session.consecutive_failures,
            topic=session.topic,
            skill=session.skill,
            last_evaluation=outcome.evaluation,
        )
        level = self._hints.select_hint_level(state)

        prompt_ctx = self._hints.build_hint_prompt_context(session, level)
        hint = generate_hint(
            prompt_ctx,
            canonical_answer=session.problem.canonical_answer,
            hint_templates=session.problem.hint_templates,
            llm_provider=self._llm,
        )

        # Persist attempt + hint atomically; this bumps hints_used and
        # current_hint_level within the one transaction (Req 10.2).
        persisted = await self._sessions.persist_attempt_with_hint(
            session.id,
            child_response=child_response,
            evaluation=outcome.evaluation,
            confidence=outcome.confidence,
            hint_level=level,
            hint_text=hint.text,
        )

        # Sync the remaining mutated session state (consecutive_failures); the
        # repository already advanced hints_used/current_hint_level, so mirror
        # them onto the domain model before writing back.
        session.hints_used += 1
        session.current_hint_level = level
        await self._sessions.update_session_state(session)

        await self._session.commit()

        return AttemptResult(
            evaluation=outcome.evaluation,
            solved=False,
            attempt_number=persisted.attempt.attempt_number,
            session_result=session.final_result,
            hint=HintPayload(level=level, text=hint.text),
        )

    async def submit_explanation(
        self, session_id: UUID, child_explanation: str
    ) -> ExplanationResult:
        """Evaluate a child's explanation and record progress (Req 8.2-8.4).

        Implements the design's Explanation Evaluation Flow, which follows a
        solved problem (Req 8.1):

        1. Load the session and store the child's explanation on it, persisting
           it via ``update_session_state`` so the reasoning the child offered is
           kept on the session record.
        2. Grade the explanation through the AI Module, which returns an
           understanding score in ``[0.0, 1.0]`` plus encouraging feedback,
           degrading to a safe low-confidence result if the LLM is unavailable
           (Req 8.2, 16.4).
        3. Record an explanation-success outcome on the child's topic progress
           when the score clears ``_EXPLANATION_SUCCESS_THRESHOLD`` — i.e. the
           child gave a "reasonable explanation" per the design's metric
           definition (Req 8.3, 11.4).
        4. Commit the whole unit, then return the score + feedback with a
           try-another offer so the caller shows encouragement and a next-problem
           option (Req 8.4).

        :raises SessionNotFoundError: if ``session_id`` is unknown.
        """

        session = await self._sessions.load_session(session_id)
        if session is None:
            raise SessionNotFoundError(session_id)

        # Keep the child's explanation on the session record (persisted below).
        session.explanation = child_explanation
        await self._sessions.update_session_state(session)

        # Grade behind the AI Module boundary (stub LLM by default, offline-safe).
        evaluation = evaluate_explanation(
            session.problem, child_explanation, provider=self._llm
        )

        # Record explanation success only for a reasonable explanation (Req 8.3).
        if evaluation.understanding_score >= _EXPLANATION_SUCCESS_THRESHOLD:
            await self._progress.record_explanation_success(
                session.child_id, session.topic
            )

        await self._session.commit()

        return ExplanationResult(
            understanding_score=evaluation.understanding_score,
            feedback=evaluation.feedback,
            can_try_another=True,
        )
