"""Explore-mode question handling — the AI Module's guided-exploration path.

Explore is the one mode where the *child* asks the question. The design's
"Explore Mode (Question → Guided Exploration)" sequence is:

``intent detection + safety filter`` → branch on the verdict:

* **unsafe** → return the predefined ``SAFETY_ESCALATION`` message and *never*
  call the ``LlmProvider`` (Req 4.4, 14.2).
* **factual curiosity (Exception_3)** → ask the model for a factual answer *with*
  added context, validate it, and return it (Req 4.3).
* **learnable concept** → ask the model for a *guiding question* that does not
  reveal the answer, validate it, and return it (Req 4.2).

This module owns the AI (natural-language) half of that flow, mirroring the other
AI Module orchestrators (:mod:`app.ai_module.hint_generation`,
:mod:`app.ai_module.open_ended_eval`, :mod:`app.ai_module.explanation_eval`): it
runs intent + safety *before* any generation, builds a provider-neutral
:class:`StructuredPrompt`, calls the injected ``LlmProvider`` (a
:class:`~app.ai_module.llm.stub.StubLlmProvider` by default, so it runs fully
offline), and validates the output before it can reach the child (Req 14.5).

It is deliberately isolated from the Solve/Challenge attempt-and-hint loop; the
Learning Engine's ``ExploreService`` orchestrates around this function and maps
its result onto the wire DTO.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.ai_module.intent import Intent, detect_intent
from app.ai_module.llm.provider import LlmProvider, StructuredPrompt
from app.ai_module.llm.stub import StubLlmProvider
from app.ai_module.safety import safety_filter
from app.domain.dto import ExploreChildContext
from app.domain.enums import ExploreKind

__all__ = [
    "ExploreGeneration",
    "explore_question",
]


# System guardrails for the *guiding question* branch (learnable concept): the
# model must lead the child to discover the answer and must not state it (Req 4.2).
_GUIDING_SYSTEM_RULES: tuple[str, ...] = (
    "You are a warm, encouraging tutor for a child aged 8 to 12, for educational "
    "use only.",
    "The child asked a question they can be guided to figure out themselves.",
    "Respond with ONE short guiding question that nudges their thinking.",
    "Do not reveal, state, or spell out the answer.",
    "Do not present yourself as the child's friend, and never include advertising.",
)

# System guardrails for the *factual answer* branch (Exception_3): the child asked
# a "how the world works" question, so answer it directly and add one interesting
# fact for context (Req 4.3).
_FACTUAL_SYSTEM_RULES: tuple[str, ...] = (
    "You are a warm, encouraging tutor for a child aged 8 to 12, for educational "
    "use only.",
    "The child asked a factual question about how the world works.",
    "Give a short, accurate answer AND add one interesting fact for context.",
    "Do not present yourself as the child's friend, and never include advertising.",
)

# Deterministic, child-safe substitutes used when a generated Explore response
# fails validation (unsafe tone / prohibited framing). Answer-free and gentle so
# the child is never blocked, mirroring the deterministic-fallback pattern used
# across the AI Module (Req 14.5, 16.4).
_GUIDING_FALLBACK: str = (
    "Great question! What do you already notice about it, and what part are you "
    "most curious about?"
)
_FACTUAL_FALLBACK: str = (
    "That's a wonderful thing to be curious about. Let's look into it together — "
    "what do you already know about it?"
)


@dataclass(frozen=True)
class ExploreGeneration:
    """The outcome of handling one Explore question, safe to surface and log.

    ``kind`` records which branch produced the result (guiding question, factual
    answer, or safe escalation). ``text`` is the final child-facing message.
    ``llm_called`` makes the safety-before-generation guarantee observable: it is
    ``False`` only on the escalation path, where no generation happened (Req 4.4).
    """

    kind: ExploreKind
    text: str
    llm_called: bool


def _build_prompt(
    question: str,
    child_context: ExploreChildContext | None,
    *,
    factual: bool,
) -> StructuredPrompt:
    """Assemble the provider-neutral Explore prompt for the chosen branch.

    The prompt carries the child's question plus optional non-PII context (age,
    grade, subject, topic). ``factual`` selects between the answer-with-context
    rules (Exception_3) and the answer-withholding guiding-question rules.
    """

    system_rules = _FACTUAL_SYSTEM_RULES if factual else _GUIDING_SYSTEM_RULES

    system_block = "System rules:\n" + "\n".join(f"- {rule}" for rule in system_rules)

    context_lines: list[str] = []
    metadata: dict[str, str] = {}
    if child_context is not None:
        if child_context.age is not None:
            context_lines.append(f"Child age: {child_context.age}")
        if child_context.grade is not None:
            context_lines.append(f"Child grade: {child_context.grade}")
        if child_context.subject:
            context_lines.append(f"Subject: {child_context.subject}")
            metadata["subject"] = child_context.subject
        if child_context.topic:
            context_lines.append(f"Topic: {child_context.topic}")
            metadata["topic"] = child_context.topic
    context_lines.append(f"Child's question: {question}")
    context_block = "Context:\n" + "\n".join(context_lines)

    if factual:
        task_block = (
            "Task:\n"
            "- Give a short, accurate factual answer to the question.\n"
            "- Add one interesting fact for extra context."
        )
    else:
        task_block = (
            "Task:\n"
            "- Ask ONE short guiding question that helps the child think it "
            "through.\n"
            "- Do not reveal the answer."
        )

    text = "\n\n".join((system_block, context_block, task_block))

    return StructuredPrompt(
        text=text,
        hint_level=None,
        system_rules=system_rules,
        metadata=metadata,
    )


def _is_output_safe(raw: str) -> bool:
    """Return ``True`` when a generated Explore response is safe to surface.

    Runs the Safety Filter over the *output* before it can reach the child
    (Req 14.5). Kept deliberately focused: unlike a hint, an Explore answer has no
    canonical answer to leak and legitimately covers open topics, so the
    hint-specific leak/off-topic checks do not apply here.
    """

    return bool(raw and raw.strip()) and safety_filter(raw).is_safe


def explore_question(
    question: str,
    child_context: ExploreChildContext | None = None,
    *,
    provider: LlmProvider | None = None,
) -> ExploreGeneration:
    """Handle an Explore ``question`` safety-first and return the response.

    Implements the design's Explore sequence end-to-end:

    1. **Intent + safety BEFORE any generation** (Req 4.1). Unsafe input returns
       the predefined escalation message with ``llm_called=False`` — the provider
       is never touched (Req 4.4, 14.2).
    2. **Learnable concept** → generate a guiding question that withholds the
       answer, validate it, and return it (Req 4.2).
    3. **Factual curiosity (Exception_3)** → generate a factual answer with added
       context, validate it, and return it (Req 4.3).

    On a validation failure the raw output is discarded and a deterministic,
    child-safe substitute is returned (Req 14.5). The function is total: it always
    returns a safe :class:`ExploreGeneration`, never raising for unsafe input or
    provider errors.

    Parameters
    ----------
    question:
        The raw question the child asked.
    child_context:
        Optional non-PII context (age/grade/subject/topic) used to age-target the
        prompt.
    provider:
        The provider used for generation. Defaults to a fresh
        :class:`~app.ai_module.llm.stub.StubLlmProvider` so the flow runs offline
        with no real model (Req 16.1, 16.3).

    Returns
    -------
    ExploreGeneration
        The branch taken, the child-facing text, and whether the LLM was called.
    """

    # 1. Intent + safety BEFORE any LLM call (Req 4.1). Unsafe short-circuits with
    #    no generation (Req 4.4, 14.2).
    intent_result = detect_intent(question)
    if intent_result.is_unsafe:
        return ExploreGeneration(
            kind=ExploreKind.SAFE_ESCALATION,
            text=intent_result.escalation_message or "",
            llm_called=False,
        )

    factual = intent_result.intent is Intent.FACTUAL_CURIOSITY
    kind = ExploreKind.FACTUAL_ANSWER if factual else ExploreKind.GUIDING_QUESTION
    fallback_text = _FACTUAL_FALLBACK if factual else _GUIDING_FALLBACK

    # 2. Generate behind the provider-agnostic boundary (stub by default).
    prompt = _build_prompt(question, child_context, factual=factual)
    active_provider = provider if provider is not None else StubLlmProvider()
    try:
        raw = active_provider.complete(prompt)
    except Exception:
        # Provider error/timeout -> deterministic, child-safe substitute.
        return ExploreGeneration(kind=kind, text=fallback_text, llm_called=True)

    # 3. Validate the output before it reaches the child (Req 14.5). On failure,
    #    discard and substitute the deterministic safe text.
    if not _is_output_safe(raw):
        return ExploreGeneration(kind=kind, text=fallback_text, llm_called=True)

    return ExploreGeneration(kind=kind, text=raw, llm_called=True)
