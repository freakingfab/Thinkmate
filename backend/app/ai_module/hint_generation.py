"""Hint phrasing orchestration — the ``generate_hint`` pipeline.

This module ties the AI Module together into the ``GenerateHint`` algorithm from
the design ("AI Orchestration Pipeline"). It is *orchestration only*: every piece
of real work lives in a dedicated module, and this file wires them in the correct,
safety-first order.

Pipeline (per the design pseudocode):

1. **Intent + safety BEFORE any LLM call** (:mod:`app.ai_module.intent` /
   :mod:`app.ai_module.safety`). Unsafe input returns the predefined safe
   escalation message and the ``LlmProvider`` is *never* called (Req 14.1, 14.2).
2. **Build the structured prompt** from the ``HintPromptContext`` via the single
   allowed bridge (:mod:`app.ai_module.prompt_builder`).
3. **Provider-agnostic generation** — ``llm_provider.complete(prompt)`` (Req 16.1).
   The provider defaults to :class:`~app.ai_module.llm.stub.StubLlmProvider` so the
   pipeline is fully functional locally with no real model or keys.
4. **Response validation** (:mod:`app.ai_module.validation`). On any failure —
   leaked canonical answer below H4, off-topic, unsafe tone, or prohibited
   best-friend/dependency/advertising framing — the raw output is discarded and
   the deterministic seed template hint for the level is substituted (Req 13.5,
   14.5, 16.1).

The canonical answer and the problem's hint templates are passed in explicitly
(not through the prompt) so validation can detect leakage and the fallback can
substitute the ground-truth phrasing — while the prompt itself stays answer-free.

The function returns a :class:`HintGenerationResult` carrying the final child-safe
text plus PII-free metadata (source, whether escalation fired, and any validation
violations) so callers can log outcomes without storing child input (Req 14.7).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import Enum

from app.ai_module.fallbacks import fallback_hint_for_level
from app.ai_module.intent import detect_intent
from app.ai_module.llm.provider import LlmProvider
from app.ai_module.llm.stub import StubLlmProvider
from app.ai_module.prompt_builder import build_structured_prompt
from app.ai_module.validation import ValidationViolation, response_validation
from app.domain.models.problem import HintTemplate
from app.learning_engine.hint_engine.prompt_context import HintPromptContext

__all__ = [
    "HintSource",
    "HintGenerationResult",
    "generate_hint",
]


class HintSource(Enum):
    """Where the returned hint text ultimately came from.

    * ``LLM`` — the provider's output passed validation and is returned as-is.
    * ``FALLBACK_TEMPLATE`` — validation failed, so the deterministic seed
      template hint was substituted (Req 13.5).
    * ``SAFE_ESCALATION`` — intent/safety flagged the input, so the predefined
      escalation message was returned and no LLM call was made (Req 14.2).
    """

    LLM = "Llm"
    FALLBACK_TEMPLATE = "FallbackTemplate"
    SAFE_ESCALATION = "SafeEscalation"


@dataclass(frozen=True)
class HintGenerationResult:
    """The outcome of :func:`generate_hint`, safe to surface and to log.

    ``text`` is the final child-facing hint. ``source`` records which branch
    produced it. ``llm_called`` makes the safety-before-generation guarantee
    observable (``False`` for the escalation path). ``violations`` lists any
    validation failures that triggered a fallback — PII-free and safe to log
    (Req 14.7).
    """

    text: str
    source: HintSource
    llm_called: bool
    violations: tuple[ValidationViolation, ...] = field(default_factory=tuple)

    @property
    def used_fallback(self) -> bool:
        """``True`` when a deterministic template was substituted for LLM output."""

        return self.source is HintSource.FALLBACK_TEMPLATE


def generate_hint(
    prompt_ctx: HintPromptContext,
    canonical_answer: str,
    hint_templates: Iterable[HintTemplate] | None = None,
    *,
    llm_provider: LlmProvider | None = None,
) -> HintGenerationResult:
    """Phrase a child-facing hint for ``prompt_ctx``, safety-first and validated.

    Implements the design's ``generate_hint`` pipeline end-to-end. See the module
    docstring for the ordered stages. The function is total: it always returns a
    safe :class:`HintGenerationResult`, never raising for unsafe input or bad
    model output.

    Parameters
    ----------
    prompt_ctx:
        The Hint Engine's strategy context (level, child, problem, latest attempt).
    canonical_answer:
        The problem's canonical answer. Used only for leak detection in validation
        and never placed into the prompt, so the provider cannot see it.
    hint_templates:
        The problem's seed :class:`HintTemplate` phrasings, used to substitute a
        ground-truth hint when validation fails. When ``None`` or missing the
        target level, a built-in default for the level is used instead.
    llm_provider:
        The provider used for generation. Defaults to a fresh
        :class:`~app.ai_module.llm.stub.StubLlmProvider` so the pipeline runs
        locally with no real model (Req 16.1, 16.3).

    Returns
    -------
    HintGenerationResult
        The final hint text plus PII-free provenance and validation metadata.
    """

    templates = list(hint_templates) if hint_templates is not None else []

    # 1. Intent + safety BEFORE any LLM call (Req 14.1, 14.2). The child's latest
    #    attempt is the only free-text input to screen here; when there is none,
    #    detect_intent treats empty input as safe.
    intent_result = detect_intent(prompt_ctx.attempt or "")
    if intent_result.is_unsafe:
        escalation = intent_result.escalation_message or ""
        return HintGenerationResult(
            text=escalation,
            source=HintSource.SAFE_ESCALATION,
            llm_called=False,
        )

    # 2. Build the structured, vendor-neutral prompt via the single bridge.
    prompt = build_structured_prompt(prompt_ctx)

    # 3. Provider-agnostic generation (LLM is replaceable; stub by default).
    provider = llm_provider if llm_provider is not None else StubLlmProvider()
    raw = provider.complete(prompt)

    # 4. Validate the output before it reaches the child. On any failure, discard
    #    and substitute the deterministic seed template for this level.
    validation = response_validation(raw, prompt, canonical_answer)
    if not validation.ok:
        fallback = fallback_hint_for_level(prompt_ctx.hint_level, templates)
        return HintGenerationResult(
            text=fallback,
            source=HintSource.FALLBACK_TEMPLATE,
            llm_called=True,
            violations=validation.violations,
        )

    return HintGenerationResult(
        text=raw,
        source=HintSource.LLM,
        llm_called=True,
    )
