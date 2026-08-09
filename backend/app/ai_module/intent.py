"""Intent detection — the classifier that runs alongside the Safety Filter.

Before any child text reaches the ``LlmProvider``, the AI Module runs
``intent detection -> safety filter`` (Req 14.1, 4.1). This module owns intent
detection: it classifies a piece of child input into one of three intents that
drive downstream behavior:

* ``UNSAFE`` — the input was flagged by the :mod:`~app.ai_module.safety` filter
  (sexual, self-harm, dangerous, or secrecy content). Unsafe *always* wins,
  regardless of any topical signal, and short-circuits to the escalation path
  with no LLM call (Req 4.4, 14.2).
* ``FACTUAL_CURIOSITY`` — a "what/why/how" style question about the world
  (Exception_3). Downstream, Explore mode answers these with a factual answer
  plus added context (Req 4.3).
* ``LEARNABLE_CONCEPT`` — the default for anything else safe: something the child
  can be guided to discover. Explore mode responds with a guiding question and
  never reveals the answer (Req 4.2).

Like the Safety Filter, this classifier is deterministic and dependency-free (a
rule/keyword matcher, not an LLM). It composes the Safety Filter so callers get a
single, safety-first verdict, and it returns the escalation message directly for
unsafe input so no generation call can slip through.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from app.ai_module.safety import (
    SafetyCategory,
    SafetyResult,
    safe_escalation_message,
    safety_filter,
)

__all__ = [
    "Intent",
    "IntentResult",
    "detect_intent",
]


class Intent(Enum):
    """The three intents child input can be classified into (safety-first).

    ``UNSAFE`` takes precedence over the other two: if the Safety Filter flags the
    input, the intent is ``UNSAFE`` no matter what else it looks like.
    """

    LEARNABLE_CONCEPT = "LearnableConcept"
    FACTUAL_CURIOSITY = "FactualCuriosity"
    UNSAFE = "Unsafe"


# Phrases that signal factual curiosity (Exception_3) — a question about how the
# world works that is best answered directly with added context rather than
# withheld behind a guiding question. Compiled case-insensitively at import.
_FACTUAL_CURIOSITY_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"^\s*why\b",
        r"^\s*how\s+(?:do|does|did|are|is|was|were|come)\b",
        r"^\s*what\s+(?:is|are|was|were|causes?|makes?|happens?)\b",
        r"^\s*where\s+(?:do|does|did|is|are)\b",
        r"^\s*when\s+(?:do|does|did|is|are|was|were)\b",
        r"^\s*who\s+(?:is|are|was|were|invented|discovered)\b",
        r"\bhow\s+(?:does|do)\s+.+\bwork\b",
    )
)


@dataclass(frozen=True)
class IntentResult:
    """The result of intent detection, carrying the safety verdict alongside.

    ``intent`` is the classification used to route downstream behavior. ``safety``
    is the underlying :class:`~app.ai_module.safety.SafetyResult` so callers can
    log *why* something was blocked without re-running the filter (Req 14.7). When
    ``intent`` is :attr:`Intent.UNSAFE`, ``escalation_message`` carries the
    predefined safe redirect and ``requires_llm`` is ``False`` — a hard signal that
    the ``LlmProvider`` must not be called (Req 14.2, 14.6).
    """

    intent: Intent
    safety: SafetyResult
    escalation_message: str | None = None

    @property
    def is_unsafe(self) -> bool:
        """``True`` when the input was flagged unsafe and must be escalated."""

        return self.intent is Intent.UNSAFE

    @property
    def requires_llm(self) -> bool:
        """Whether downstream handling is *permitted* to call the LLM provider.

        ``False`` for unsafe input, which must follow the escalation path with no
        generation call (Req 14.2). Safe intents return ``True`` (generation may
        proceed after prompt assembly).
        """

        return not self.is_unsafe


def detect_intent(text: str) -> IntentResult:
    """Classify child ``text`` into an :class:`Intent`, safety first.

    The Safety Filter runs first (Req 14.1). If it flags the input, the result is
    :attr:`Intent.UNSAFE` with the predefined escalation message attached and no
    further topical analysis — this is what guarantees unsafe input never reaches
    the ``LlmProvider`` (Req 4.4, 14.2, 14.6).

    For safe input, the text is checked against factual-curiosity cues
    (Exception_3, Req 4.3). Anything else safe defaults to
    :attr:`Intent.LEARNABLE_CONCEPT` (Req 4.2).

    Parameters
    ----------
    text:
        The raw child input to classify.

    Returns
    -------
    IntentResult
        The intent plus the underlying safety verdict; for unsafe input, the
        escalation message is populated and ``requires_llm`` is ``False``.
    """

    safety = safety_filter(text)
    if safety.category is not SafetyCategory.SAFE:
        return IntentResult(
            intent=Intent.UNSAFE,
            safety=safety,
            escalation_message=safe_escalation_message(),
        )

    if _looks_like_factual_curiosity(text):
        return IntentResult(intent=Intent.FACTUAL_CURIOSITY, safety=safety)

    return IntentResult(intent=Intent.LEARNABLE_CONCEPT, safety=safety)


def _looks_like_factual_curiosity(text: str) -> bool:
    """Return ``True`` when ``text`` reads as a factual "how the world works" ask.

    Pure helper over :data:`_FACTUAL_CURIOSITY_PATTERNS`; deterministic on input.
    """

    return any(pattern.search(text) for pattern in _FACTUAL_CURIOSITY_PATTERNS)
