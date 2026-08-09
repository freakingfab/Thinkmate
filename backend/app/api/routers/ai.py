"""The isolated AI Module router — the AI Engine's own HTTP surface (Task 13.2).

The design treats the AI Module as an isolated, replaceable service: natural
language only, owning none of the learning strategy. This router exposes its four
capabilities as their own endpoints under an ``/ai`` prefix so the module is
cleanly separable and could later be lifted into a standalone FastAPI app without
touching the Learning Engine:

* ``POST /ai/intent`` — classify child text → intent kind + safety verdict
  (Req 4.1, 14.1). Uses :meth:`AIService.detect_intent`.
* ``POST /ai/hints`` — phrase a validated, child-safe hint for a Hint Engine
  prompt context (Req 13.1). Uses :meth:`AIService.generate_hint`.
* ``POST /ai/evaluate`` — grade an open-ended response (Req 7.2). Uses
  :meth:`AIService.evaluate_open_ended`.
* ``POST /ai/evaluate-explanation`` — score an explanation + return feedback
  (Req 8.2). Uses :meth:`AIService.evaluate_explanation`.

All four run behind the :class:`~app.ai_module.service.AIService` Protocol, which
holds the replaceable :class:`LlmProvider` (a :class:`StubLlmProvider` by
default). The Learning Service calls the underlying ``ai_module`` functions
directly through the same provider-agnostic boundary — never the reverse — so the
dependency direction stays one-way and the LLM remains swappable (Req 16.1, 16.2).

Auth note: these are *internal* AI-capability endpoints. Because they are
network-exposed, they require the same parent-auth dependency
(:data:`CurrentParentId`) as every other endpoint, so they are never open. In
production the AI Module would additionally sit behind the API gateway / internal
network rather than being reachable directly.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.ai_module.service import AIService, DefaultAiService
from app.api.deps import CurrentParentId
from app.api.schemas.ai import (
    EvaluateExplanationRequest,
    EvaluateExplanationResponse,
    EvaluateRequest,
    EvaluateResponse,
    HintRequest,
    HintResponse,
    IntentRequest,
    IntentResponse,
)

router = APIRouter(prefix="/ai", tags=["ai-module"])


def get_ai_service() -> AIService:
    """Provide the AI Module facade as a dependency.

    Defaults to a :class:`DefaultAiService` backed by a
    :class:`~app.ai_module.llm.stub.StubLlmProvider`, so the endpoints run fully
    offline with no external model or API keys. Overridable in tests (or wired to
    a real provider) via FastAPI's dependency overrides, which is exactly the
    swap point that keeps the LLM replaceable (Req 16.1, 16.3).
    """

    return DefaultAiService()


AIServiceDep = Annotated[AIService, Depends(get_ai_service)]


@router.post("/intent", response_model=IntentResponse)
async def detect_intent(
    request: IntentRequest,
    _parent_id: CurrentParentId,
    ai: AIServiceDep,
) -> IntentResponse:
    """Classify child text into an intent + safety verdict (Req 4.1, 14.1).

    Safety runs first: unsafe input is classified ``UNSAFE`` with the predefined
    escalation message and ``requires_llm=False`` — no LLM call is made (Req 4.4,
    14.2).
    """

    return IntentResponse.from_result(ai.detect_intent(request.text))


@router.post("/hints", response_model=HintResponse)
async def generate_hint(
    request: HintRequest,
    _parent_id: CurrentParentId,
    ai: AIServiceDep,
) -> HintResponse:
    """Phrase a validated, child-safe hint for a Hint Engine prompt context.

    The pipeline runs intent + safety, builds an answer-free prompt, generates,
    then validates; on any failure it substitutes the deterministic seed template
    for the level so the canonical answer never leaks below H4 (Req 13.1, 13.5).
    """

    result = ai.generate_hint(
        request.to_prompt_context(),
        request.canonical_answer,
        [t.to_template() for t in request.hint_templates],
    )
    return HintResponse.from_result(result)


@router.post("/evaluate", response_model=EvaluateResponse)
async def evaluate_open_ended(
    request: EvaluateRequest,
    _parent_id: CurrentParentId,
    ai: AIServiceDep,
) -> EvaluateResponse:
    """Grade an open-ended child response and return the outcome (Req 7.2).

    Safety-first and failure-tolerant: on a safety block, provider error, or
    unparseable output it degrades to a gentle ``UNCLEAR`` with a clarifying
    prompt (Req 16.4).
    """

    result = ai.evaluate_open_ended(request.problem.to_problem(), request.child_response)
    return EvaluateResponse.from_result(result)


@router.post("/evaluate-explanation", response_model=EvaluateExplanationResponse)
async def evaluate_explanation(
    request: EvaluateExplanationRequest,
    _parent_id: CurrentParentId,
    ai: AIServiceDep,
) -> EvaluateExplanationResponse:
    """Score how well an explanation shows understanding + return feedback (Req 8.2).

    Always returns an encouraging, child-safe result; on any failure it degrades
    to a safe, low-confidence fallback rather than blocking the child (Req 16.4).
    """

    result = ai.evaluate_explanation(
        request.problem.to_problem(),
        request.child_explanation,
        request.expected_reasoning,
    )
    return EvaluateExplanationResponse.from_result(result)


__all__ = ["router", "get_ai_service"]
