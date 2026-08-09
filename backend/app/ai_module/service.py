"""The ``AIService`` facade — one injectable object grouping the AI Module's four
natural-language capabilities behind a single provider-agnostic boundary.

The AI Module is deliberately a collection of small, focused functions
(:func:`~app.ai_module.intent.detect_intent`,
:func:`~app.ai_module.hint_generation.generate_hint`,
:func:`~app.ai_module.open_ended_eval.evaluate_open_ended`,
:func:`~app.ai_module.explanation_eval.evaluate_explanation`). Callers that need
the whole capability set — notably the isolated AI Module HTTP router and the
Learning Service — want a *single* object to depend on rather than four loose
functions plus a hand-wired :class:`LlmProvider`.

This module provides exactly that:

* :class:`AIService` — the structural :class:`typing.Protocol` the design refers
  to (``detect_intent`` / ``generate_hint`` / ``evaluate_open_ended`` /
  ``evaluate_explanation``). Depending on the Protocol keeps callers decoupled
  from the concrete wiring, so the LLM stays replaceable (Req 16.1).
* :class:`DefaultAiService` — a thin concrete facade that holds one
  :class:`LlmProvider` (a :class:`StubLlmProvider` by default, so the whole
  service runs offline with no keys) and delegates each call to the existing
  function, injecting the provider where required. It adds no strategy of its
  own — every pedagogical decision still lives in the deterministic Learning
  Engine (Req 16.2).

The dependency direction is preserved: this facade lives *inside* ``ai_module``
and imports only from ``ai_module`` and the shared domain. It never imports from
``learning_engine`` (except the ``HintPromptContext`` carrier the Hint Engine
hands in), so the AI Module never depends on the Learning Engine's strategy.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol, runtime_checkable

from app.ai_module.explanation_eval import ExplanationEvaluation, evaluate_explanation
from app.ai_module.hint_generation import HintGenerationResult, generate_hint
from app.ai_module.intent import IntentResult, detect_intent
from app.ai_module.llm.provider import LlmProvider
from app.ai_module.llm.stub import StubLlmProvider
from app.ai_module.open_ended_eval import OpenEndedEvaluation, evaluate_open_ended
from app.domain.models.problem import HintTemplate, Problem
from app.learning_engine.hint_engine.prompt_context import HintPromptContext

__all__ = ["AIService", "DefaultAiService"]


@runtime_checkable
class AIService(Protocol):
    """The four natural-language capabilities the AI Module exposes.

    A structural contract (no base class required): anything providing these four
    methods satisfies it. The HTTP router and the Learning Service depend on this
    Protocol, never on a concrete provider, which is what keeps the underlying
    LLM replaceable without touching learning strategy (Req 16.1, 16.2).
    """

    def detect_intent(self, text: str) -> IntentResult:
        """Classify child ``text`` (safety-first) into an intent + safety verdict."""
        ...

    def generate_hint(
        self,
        prompt_ctx: HintPromptContext,
        canonical_answer: str,
        hint_templates: Iterable[HintTemplate] | None = None,
    ) -> HintGenerationResult:
        """Phrase a validated, child-safe hint for ``prompt_ctx``."""
        ...

    def evaluate_open_ended(
        self, problem: Problem, child_response: str
    ) -> OpenEndedEvaluation:
        """Grade an open-ended ``child_response`` against ``problem``."""
        ...

    def evaluate_explanation(
        self,
        problem: Problem,
        child_explanation: str,
        expected_reasoning: str | None = None,
    ) -> ExplanationEvaluation:
        """Score how well ``child_explanation`` shows understanding of ``problem``."""
        ...


class DefaultAiService:
    """The default :class:`AIService`, backed by one injectable ``LlmProvider``.

    A thin facade: it owns the single provider the AI Module's generation paths
    need and delegates each call to the corresponding module-level function,
    passing that provider through. Intent detection is pure and needs no provider.

    Parameters
    ----------
    provider:
        The :class:`LlmProvider` used for every generation call. Defaults to a
        fresh :class:`~app.ai_module.llm.stub.StubLlmProvider` so the service is
        fully functional locally with no real model or API keys (Req 16.1, 16.3).
    """

    def __init__(self, provider: LlmProvider | None = None) -> None:
        self._provider: LlmProvider = provider if provider is not None else StubLlmProvider()

    @property
    def provider(self) -> LlmProvider:
        """The underlying provider — exposed for introspection/tests only."""

        return self._provider

    def detect_intent(self, text: str) -> IntentResult:
        """Delegate to :func:`app.ai_module.intent.detect_intent` (no LLM call)."""

        return detect_intent(text)

    def generate_hint(
        self,
        prompt_ctx: HintPromptContext,
        canonical_answer: str,
        hint_templates: Iterable[HintTemplate] | None = None,
    ) -> HintGenerationResult:
        """Delegate to :func:`app.ai_module.hint_generation.generate_hint`.

        The provider is injected here so the pipeline's safety → prompt →
        generate → validate → fallback stages all run against this service's
        replaceable provider.
        """

        return generate_hint(
            prompt_ctx,
            canonical_answer,
            hint_templates,
            llm_provider=self._provider,
        )

    def evaluate_open_ended(
        self, problem: Problem, child_response: str
    ) -> OpenEndedEvaluation:
        """Delegate to :func:`app.ai_module.open_ended_eval.evaluate_open_ended`."""

        return evaluate_open_ended(problem, child_response, provider=self._provider)

    def evaluate_explanation(
        self,
        problem: Problem,
        child_explanation: str,
        expected_reasoning: str | None = None,
    ) -> ExplanationEvaluation:
        """Delegate to :func:`app.ai_module.explanation_eval.evaluate_explanation`."""

        return evaluate_explanation(
            problem,
            child_explanation,
            provider=self._provider,
            expected_reasoning=expected_reasoning,
        )
