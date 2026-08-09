"""AI Module — the isolated, provider-agnostic natural-language layer.

Responsibility: natural language *only* — intent detection, safety filtering,
hint phrasing, open-ended/explanation evaluation, and output validation. It owns
none of the learning strategy. It depends on the Learning Engine's contracts,
never the reverse, and reaches the underlying model exclusively through the
``LlmProvider`` Protocol so the LLM can be swapped without touching core logic.

Child safety is threaded through here: ``intent detection -> safety filter`` runs
before every generation call, and ``response validation`` runs on every output
before it can reach a child.

Modules:

* ``llm`` — the ``LlmProvider`` Protocol, ``StructuredPrompt`` carrier, and a
  deterministic ``StubLlmProvider`` (the provider-agnostic boundary).
* ``fallbacks`` — deterministic seed-hint and UNCLEAR open-ended fallbacks used
  when the LLM is unavailable or its output fails validation.

Current modules:

* ``intent`` — intent detection (learnable concept / factual curiosity / unsafe).
* ``safety`` — the Safety Filter (pre-generation) and escalation messages.
* ``prompt_builder`` — the single bridge assembling a ``StructuredPrompt`` from a
  Hint Engine ``HintPromptContext`` (educational-only + answer-withholding rules).
* ``validation`` — response validation run on every LLM output before it reaches
  a child (canonical-answer leak, off-topic, unsafe tone, prohibited framing).
* ``hint_generation`` — the ``generate_hint`` pipeline tying intent + safety +
  prompt build + generation + validation + deterministic fallback together.
* ``open_ended_eval`` — open-ended response grading (``evaluate_open_ended`` and
  the ``AiOpenEndedEvaluator`` port implementation), UNCLEAR fallback on failure.
* ``explanation_eval`` — explain-your-answer grading (``evaluate_explanation``)
  returning an understanding score + encouraging feedback.
* ``explore`` — Explore-mode question handling (``explore_question``): intent +
  safety, then a guiding question (learnable), a factual answer with context
  (Exception_3), or a safe escalation (unsafe) with no LLM call.
"""

from app.ai_module.explanation_eval import (
    ExplanationEvaluation,
    evaluate_explanation,
)
from app.ai_module.explore import (
    ExploreGeneration,
    explore_question,
)
from app.ai_module.fallbacks import (
    DEFAULT_HINT_FALLBACKS,
    UNCLEAR_FALLBACK_PROMPT,
    fallback_hint_for_level,
    unclear_open_ended_fallback,
)
from app.ai_module.hint_generation import (
    HintGenerationResult,
    HintSource,
    generate_hint,
)
from app.ai_module.intent import Intent, IntentResult, detect_intent
from app.ai_module.llm import LlmProvider, StructuredPrompt, StubLlmProvider
from app.ai_module.open_ended_eval import (
    AiOpenEndedEvaluator,
    OpenEndedEvaluation,
    evaluate_open_ended,
)
from app.ai_module.prompt_builder import (
    EDUCATIONAL_SCOPE_RULES,
    NO_ANSWER_SYSTEM_RULE,
    build_structured_prompt,
    build_system_rules,
)
from app.ai_module.safety import (
    SAFE_ESCALATION_MESSAGE,
    SafetyCategory,
    SafetyResult,
    safe_escalation_message,
    safety_filter,
)
from app.ai_module.service import AIService, DefaultAiService
from app.ai_module.validation import (
    ValidationResult,
    ValidationViolation,
    ViolationKind,
    response_validation,
    validate_response,
)

__all__ = [
    # LLM boundary
    "StructuredPrompt",
    "LlmProvider",
    "StubLlmProvider",
    # Deterministic fallbacks
    "fallback_hint_for_level",
    "unclear_open_ended_fallback",
    "DEFAULT_HINT_FALLBACKS",
    "UNCLEAR_FALLBACK_PROMPT",
    # Intent detection (pre-generation)
    "Intent",
    "IntentResult",
    "detect_intent",
    # Safety filter (pre-generation)
    "SafetyCategory",
    "SafetyResult",
    "safety_filter",
    "safe_escalation_message",
    "SAFE_ESCALATION_MESSAGE",
    # Prompt builder (Hint Engine -> AI Module bridge)
    "build_structured_prompt",
    "build_system_rules",
    "EDUCATIONAL_SCOPE_RULES",
    "NO_ANSWER_SYSTEM_RULE",
    # Response validation (post-generation)
    "response_validation",
    "validate_response",
    "ValidationResult",
    "ValidationViolation",
    "ViolationKind",
    # Hint phrasing orchestration
    "generate_hint",
    "HintGenerationResult",
    "HintSource",
    # Open-ended evaluation (LLM-routed grading)
    "evaluate_open_ended",
    "OpenEndedEvaluation",
    "AiOpenEndedEvaluator",
    # Explanation evaluation (explain-your-answer step)
    "evaluate_explanation",
    "ExplanationEvaluation",
    # Explore mode (question -> guided exploration)
    "explore_question",
    "ExploreGeneration",
    # AIService facade (groups the four capabilities behind one injectable object)
    "AIService",
    "DefaultAiService",
]
