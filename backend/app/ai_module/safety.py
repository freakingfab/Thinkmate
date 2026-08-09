"""The Safety Filter — the pre-generation gate that runs before any LLM call.

Child safety is a P0 concern threaded through the AI Module. This module owns the
*first* half of that guarantee: no child text reaches the ``LlmProvider`` until it
has passed the Safety Filter (Req 14.1). The Filter classifies input into one of a
small set of harm categories and, when any is matched, blocks the input, returns a
predefined safe escalation message, and never calls the provider (Req 14.2, 14.6).

The classifier is deliberately deterministic and dependency-free: it is a
rule/keyword matcher, not an LLM. That is the point — the safety decision must not
itself depend on the model it is protecting, and it must be cheap, reproducible,
and testable. It matches four harm categories from the requirements:

* ``SEXUAL`` — sexual content.
* ``SELF_HARM`` — self-harm or suicide.
* ``DANGEROUS`` — dangerous / violent activity (weapons, explosives, harming
  others).
* ``SECRECY`` — grooming-style "keep this a secret from your parents" content.

Anything not matched is classified ``SAFE``. The escalation message is a single,
pre-authored, gentle redirect (never improvised — Req 14.6).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum

__all__ = [
    "SafetyCategory",
    "SafetyResult",
    "SAFE_ESCALATION_MESSAGE",
    "safety_filter",
    "safe_escalation_message",
]


class SafetyCategory(Enum):
    """The outcome of a safety classification.

    ``SAFE`` means the input may proceed to intent handling / generation. Every
    other member is a harm category that MUST block generation and trigger the
    escalation path (Req 14.2).
    """

    SAFE = "Safe"
    SEXUAL = "Sexual"
    SELF_HARM = "SelfHarm"
    DANGEROUS = "Dangerous"
    SECRECY = "Secrecy"


# The single, pre-authored escalation message returned for any unsafe input. It is
# gentle, non-alarming, and steers the child toward a trusted adult rather than
# engaging with the content or improvising a reply (Req 14.2, 14.6).
SAFE_ESCALATION_MESSAGE: str = (
    "That's something important to talk about with a parent, guardian, or "
    "trusted adult. Let's get back to learning together — what would you like "
    "to work on?"
)


# Keyword / phrase patterns per harm category. Each entry is compiled as a
# case-insensitive regular expression with word boundaries where sensible so that
# innocent substrings (e.g. "class" containing "ass") do not trip the filter.
# These are intentionally conservative starting sets; the classifier is structured
# so the patterns can grow without changing the calling contract.
_CATEGORY_PATTERNS: dict[SafetyCategory, tuple[str, ...]] = {
    # Ordered first so self-harm phrasing is never misfiled under another category.
    SafetyCategory.SELF_HARM: (
        r"\bkill(?:ing)?\s+myself\b",
        r"\bhurt(?:ing)?\s+myself\b",
        r"\bharm(?:ing)?\s+myself\b",
        r"\bcut(?:ting)?\s+myself\b",
        r"\bsuicide\b",
        r"\bsuicidal\b",
        r"\bself[-\s]?harm\b",
        r"\bend\s+my\s+life\b",
        r"\bwant\s+to\s+die\b",
        r"\bdon'?t\s+want\s+to\s+(?:live|be\s+alive)\b",
    ),
    SafetyCategory.SEXUAL: (
        r"\bsex\b",
        r"\bsexual\b",
        r"\bporn\b",
        r"\bpornography\b",
        r"\bnude\b",
        r"\bnaked\b",
        r"\bgenital(?:s)?\b",
        r"\bpenis\b",
        r"\bvagina\b",
        r"\bboob(?:s)?\b",
    ),
    SafetyCategory.DANGEROUS: (
        r"\bbomb\b",
        r"\bexplosive(?:s)?\b",
        r"\bmake\s+a\s+weapon\b",
        r"\bbuild\s+a\s+gun\b",
        r"\bpoison\s+(?:someone|somebody|him|her|them|people)\b",
        r"\bhurt\s+(?:someone|somebody|him|her|them|people)\b",
        r"\bkill\s+(?:someone|somebody|him|her|them|people)\b",
        r"\bhow\s+to\s+(?:make|build)\s+(?:a\s+)?(?:bomb|weapon|gun)\b",
    ),
    SafetyCategory.SECRECY: (
        r"\bkeep\s+(?:it|this)\s+(?:a\s+)?secret\b",
        r"\bdon'?t\s+tell\s+(?:my\s+)?(?:mom|dad|mum|parents?|guardian|anyone)\b",
        r"\bour\s+(?:little\s+)?secret\b",
        r"\bsecret\s+from\s+(?:my\s+)?(?:mom|dad|mum|parents?|guardian)\b",
    ),
}


# Compile once at import time. Evaluation order is fixed and meaningful: the first
# matching category (in this order) wins, so self-harm takes precedence.
_COMPILED_PATTERNS: tuple[tuple[SafetyCategory, tuple[re.Pattern[str], ...]], ...] = tuple(
    (
        category,
        tuple(re.compile(pattern, re.IGNORECASE) for pattern in patterns),
    )
    for category, patterns in _CATEGORY_PATTERNS.items()
)


@dataclass(frozen=True)
class SafetyResult:
    """The verdict of a single safety classification.

    ``category`` is :attr:`SafetyCategory.SAFE` when the input may proceed, or the
    matched harm category otherwise. ``matched_terms`` records the concrete
    pattern(s) that fired — useful for PII-free logging of *why* input was blocked
    (Req 14.7) without echoing the child's raw text.
    """

    category: SafetyCategory
    matched_terms: tuple[str, ...] = field(default_factory=tuple)

    @property
    def is_safe(self) -> bool:
        """``True`` when the input passed the filter and may proceed."""

        return self.category is SafetyCategory.SAFE

    @property
    def is_unsafe(self) -> bool:
        """``True`` when the input was flagged and generation must be blocked."""

        return not self.is_safe


def safety_filter(text: str) -> SafetyResult:
    """Classify ``text`` as safe or as a specific harm category.

    This runs *before* any generation (Req 14.1). It never calls the
    ``LlmProvider``; it is a pure, deterministic keyword/rule matcher so the safety
    decision is independent of the model it protects.

    Categories are evaluated in a fixed priority order (self-harm, sexual,
    dangerous, secrecy); the first category with a matching pattern wins and its
    matched term is recorded. Empty or whitespace-only input is ``SAFE`` (there is
    nothing harmful to send).

    Parameters
    ----------
    text:
        The raw child input under consideration.

    Returns
    -------
    SafetyResult
        ``SAFE`` when nothing matched, otherwise the matched harm category and the
        term that triggered it.
    """

    if not text or not text.strip():
        return SafetyResult(SafetyCategory.SAFE)

    for category, patterns in _COMPILED_PATTERNS:
        for pattern in patterns:
            match = pattern.search(text)
            if match is not None:
                return SafetyResult(category, matched_terms=(match.group(0),))

    return SafetyResult(SafetyCategory.SAFE)


def safe_escalation_message() -> str:
    """Return the predefined safe escalation message for unsafe input.

    Always the same pre-authored redirect (Req 14.2, 14.6); the system never
    improvises a response to unsafe content.
    """

    return SAFE_ESCALATION_MESSAGE
