"""Explore Service — the Learning Engine's entry point for Explore mode.

Solve and Challenge run through the shared attempt-and-hint loop
(:class:`~app.learning_engine.learning.service.LearningService`); Explore is
fundamentally different because the *child* asks a question and there is no
problem to grade. The design routes an Explore question through the AI Module:

``intent + safety`` → guiding question (learnable, Req 4.2) / factual answer with
context (Exception_3, Req 4.3) / safe escalation (unsafe, no LLM call, Req 4.4).

This service is the thin, deterministic orchestration seam between the child
surface and that AI-Module flow. It owns *no* natural-language logic itself — all
intent detection, safety filtering, prompt building, generation, and output
validation live in :func:`app.ai_module.explore.explore_question`. The service's
whole job is to:

1. hand the raw question + non-PII child context to the AI Module (which runs
   intent + safety before any generation — Req 4.1), and
2. map the AI Module's :class:`~app.ai_module.explore.ExploreGeneration` onto the
   wire :class:`~app.domain.dto.ExploreResponse`.

Keeping it standalone (rather than folding it into the attempt loop) preserves
the design's separation: the deterministic Solve/Challenge loop stays untouched,
and the router (task 13) can call this service directly. The LLM defaults to the
offline :class:`~app.ai_module.llm.stub.StubLlmProvider`, so everything runs with
no external services.
"""

from __future__ import annotations

from app.ai_module.explore import explore_question
from app.ai_module.llm.provider import LlmProvider
from app.ai_module.llm.stub import StubLlmProvider
from app.domain.dto import ExploreRequest, ExploreResponse

__all__ = ["ExploreService"]


class ExploreService:
    """Routes an Explore question through the AI Module and shapes the response.

    Parameters
    ----------
    llm_provider:
        The provider used for generation, injected so tests can script the
        (stub) model and production can swap in a real one (Req 16.1, 16.3).
        Defaults to a :class:`~app.ai_module.llm.stub.StubLlmProvider` so the
        service runs fully offline.

    The service is intentionally stateless and persistence-free: an Explore turn
    is a single question/answer exchange, not a graded ``LearningSession``, so it
    takes no database session (unlike the Solve/Challenge ``LearningService``).
    """

    def __init__(self, *, llm_provider: LlmProvider | None = None) -> None:
        self._llm = llm_provider or StubLlmProvider()

    async def explore(self, request: ExploreRequest) -> ExploreResponse:
        """Answer an Explore ``request`` via the AI Module (Req 4.1-4.4).

        Delegates to :func:`app.ai_module.explore.explore_question`, which runs
        intent + safety *before* any generation and returns exactly one of a
        guiding question (Req 4.2), a factual answer with context (Req 4.3), or
        the safe escalation message with no LLM call (Req 4.4). The resulting
        :class:`~app.ai_module.explore.ExploreGeneration` is mapped 1:1 onto the
        :class:`~app.domain.dto.ExploreResponse` wire shape.

        The method is ``async`` to match the rest of the Learning Service surface
        and to let a real async provider slot in later; the stub work itself is
        synchronous and CPU-cheap.
        """

        generation = explore_question(
            request.question,
            request.child_context,
            provider=self._llm,
        )

        return ExploreResponse(
            kind=generation.kind,
            text=generation.text,
            llm_called=generation.llm_called,
        )
