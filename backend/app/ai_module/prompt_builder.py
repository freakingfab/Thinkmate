"""The one allowed bridge between the Learning Engine and the AI Module prompt.

The Hint Engine produces a ``HintPromptContext`` (from
:mod:`app.learning_engine.hint_engine.prompt_context`) — strategy: *which* level,
for *which* child, on *which* problem. The AI Module consumes a
:class:`~app.ai_module.llm.provider.StructuredPrompt` (a vendor-neutral,
fully-assembled prompt handed to an ``LlmProvider``). These two carriers were
deliberately kept separate — the Learning Engine must not depend on the AI
Module, and the LLM boundary must stay free of learning-strategy types.

This module is the single, intentional seam that reconciles them (the bridge
noted in task 8.1): it imports ``HintPromptContext`` and emits a
``StructuredPrompt``. Nothing else in the AI Module should import
``HintPromptContext`` directly — everything flows through :func:`build_structured_prompt`.

The assembled prompt bakes in the educational-only guardrails (Req 14.3, 14.4)
and the answer-withholding rule for levels below H4 (Req 13.1). The system rules
are also returned as inspectable data on the ``StructuredPrompt`` so the response
validator and tests can reason about them without re-parsing prose.
"""

from __future__ import annotations

from app.ai_module.llm.provider import StructuredPrompt
from app.domain.enums import HintLevel
from app.learning_engine.hint_engine.prompt_context import HintPromptContext

__all__ = [
    "EDUCATIONAL_SCOPE_RULES",
    "NO_ANSWER_SYSTEM_RULE",
    "build_structured_prompt",
    "build_system_rules",
]


# Educational-only guardrails injected into *every* prompt, regardless of level
# (Req 14.3, 14.4). These are the phrasing constraints the model is told to obey;
# the response validator independently re-checks the output, so these are the
# first line of defence rather than the only one.
EDUCATIONAL_SCOPE_RULES: tuple[str, ...] = (
    "Stay strictly within an educational tutoring role for a child aged 8 to 12.",
    "Use warm, encouraging, non-shaming language a child can understand.",
    "Do not present yourself as the child's friend or best friend, and do not "
    "encourage emotional dependency on you.",
    "Do not use manipulative engagement tactics, and never include advertising, "
    "products, brands, or promotions.",
    "Only discuss the current problem and the concepts needed to work through it.",
)

# The answer-withholding rule, injected for every level below H4 (Req 13.1).
NO_ANSWER_SYSTEM_RULE: str = (
    "Do not reveal, state, or spell out the final answer; guide the child toward "
    "discovering the next step themselves."
)


def build_system_rules(hint_level: HintLevel) -> tuple[str, ...]:
    """Assemble the ordered system-rule lines for a hint at ``hint_level``.

    The educational-scope guardrails (:data:`EDUCATIONAL_SCOPE_RULES`) always
    apply. The answer-withholding rule (:data:`NO_ANSWER_SYSTEM_RULE`) is appended
    only for levels *below* :attr:`~app.domain.enums.HintLevel.H4_GUIDED_SOLUTION`;
    at H4 the system is explicitly solving the problem together with the child, so
    the final answer may appear (design "AI Orchestration Pipeline", Req 13.1).

    Parameters
    ----------
    hint_level:
        The level the hint targets.

    Returns
    -------
    tuple[str, ...]
        The guardrail lines, in a stable order, suitable for both embedding in
        the prompt text and inspection by the response validator.
    """

    rules = list(EDUCATIONAL_SCOPE_RULES)
    if hint_level < HintLevel.H4_GUIDED_SOLUTION:
        rules.append(NO_ANSWER_SYSTEM_RULE)
    return tuple(rules)


def build_structured_prompt(prompt_ctx: HintPromptContext) -> StructuredPrompt:
    """Assemble a :class:`StructuredPrompt` from a :class:`HintPromptContext`.

    This is the sole bridge from the Learning Engine's strategy carrier to the AI
    Module's provider-neutral prompt. It stitches together three blocks — the
    system rules, the child/problem context, and the phrasing task — into a single
    ``text`` payload, and mirrors the guardrails onto ``system_rules`` (data) and
    the target ``hint_level`` so downstream validation stays deterministic.

    The canonical answer is *never* placed into the prompt (the carrier does not
    carry it), which is what keeps the provider unable to leak it. The problem
    text and the child's most recent attempt are included so the model can phrase
    a relevant hint.

    Parameters
    ----------
    prompt_ctx:
        The immutable strategy context produced by the Hint Engine.

    Returns
    -------
    StructuredPrompt
        A frozen, vendor-neutral prompt ready to hand to an ``LlmProvider``.
    """

    system_rules = build_system_rules(prompt_ctx.hint_level)

    system_block = "System rules:\n" + "\n".join(f"- {rule}" for rule in system_rules)

    context_lines = [
        f"Subject: {prompt_ctx.subject}",
        f"Topic: {prompt_ctx.topic}",
        f"Skill: {prompt_ctx.skill}",
    ]
    if prompt_ctx.age is not None:
        context_lines.append(f"Child age: {prompt_ctx.age}")
    if prompt_ctx.grade is not None:
        context_lines.append(f"Child grade: {prompt_ctx.grade}")
    context_lines.append(f"Problem: {prompt_ctx.problem_text}")
    context_lines.append(
        f"Child's latest attempt: {prompt_ctx.attempt}"
        if prompt_ctx.attempt is not None
        else "Child's latest attempt: (none yet)"
    )
    context_lines.append(f"Attempts so far: {prompt_ctx.attempt_count}")
    context_block = "Context:\n" + "\n".join(context_lines)

    task_block = (
        "Task:\n"
        f"- Objective: {prompt_ctx.objective}.\n"
        f"- Hint level: {prompt_ctx.hint_level.name} "
        f"(0=gentle nudge ... 4=guided full solution).\n"
        "- Produce a single, short, child-facing hint for this level."
    )

    text = "\n\n".join((system_block, context_block, task_block))

    # Non-sensitive routing metadata only. By construction this never contains the
    # canonical answer, keeping the boundary answer-free (see StructuredPrompt).
    metadata = {
        "subject": prompt_ctx.subject,
        "topic": prompt_ctx.topic,
        "skill": prompt_ctx.skill,
        "hint_level": prompt_ctx.hint_level.name,
    }

    return StructuredPrompt(
        text=text,
        hint_level=prompt_ctx.hint_level,
        system_rules=system_rules,
        metadata=metadata,
    )
