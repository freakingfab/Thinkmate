"""Deterministic fallbacks used when the LLM is unavailable or its output fails.

This module is the safety net behind the design's "AI module unavailable"
scenario (Error Handling scenario 1) and Req 16.4: when the provider times out,
is unreachable, or returns output that fails validation, the child experience
degrades gracefully to deterministic, pre-authored text rather than blocking.

Two fallbacks live here:

* :func:`fallback_hint_for_level` — returns the seed :class:`HintTemplate` text
  for a given :class:`HintLevel`. If the problem supplied a matching template it
  is used verbatim (the ground-truth phrasing); otherwise a sensible built-in
  default per level (H0..H4) is returned so a hint is *always* available.
* :data:`UNCLEAR_FALLBACK_PROMPT` / :func:`unclear_open_ended_fallback` — the
  gentle "Tell me a bit more" clarifying prompt returned when open-ended
  evaluation cannot complete (timeout / validation failure), pairing with an
  ``UNCLEAR`` evaluation.

Everything here is pure and deterministic: identical inputs always yield
identical output, which is what makes these safe fallbacks.
"""

from __future__ import annotations

from collections.abc import Iterable

from app.domain.enums import HintLevel
from app.domain.models.problem import HintTemplate

__all__ = [
    "DEFAULT_HINT_FALLBACKS",
    "UNCLEAR_FALLBACK_PROMPT",
    "fallback_hint_for_level",
    "unclear_open_ended_fallback",
]


# Built-in, answer-free default phrasings per level, used when a problem carries
# no seed HintTemplate for the requested level. Ordered gentlest (H0) to most
# guided (H4). Only H4 is permitted to walk through the full solution; the
# gentler levels deliberately withhold the final answer.
DEFAULT_HINT_FALLBACKS: dict[HintLevel, str] = {
    HintLevel.H0_ENCOURAGE: (
        "You've got this — take another look and tell me what you notice first."
    ),
    HintLevel.H1_RECALL: (
        "Think back to what we've practiced. What do you already know that could help here?"
    ),
    HintLevel.H2_CONCEPT: (
        "Which idea or rule does this problem remind you of? Start from that concept."
    ),
    HintLevel.H3_CONCRETE_STEP: (
        "Try one small step: pick the very first thing you'd do and give it a go."
    ),
    HintLevel.H4_GUIDED_SOLUTION: (
        "Let's walk through it together, one step at a time, until we reach the answer."
    ),
}


# The gentle clarifying prompt for open-ended evaluations that cannot complete.
# Pairs with an UNCLEAR evaluation (Req 16.4, Error Handling scenario 1).
UNCLEAR_FALLBACK_PROMPT: str = "Tell me a bit more about your thinking so I can help."


def fallback_hint_for_level(
    level: HintLevel,
    hint_templates: Iterable[HintTemplate] | None = None,
) -> str:
    """Return the deterministic seed hint text for ``level``.

    Resolution order:

    1. If ``hint_templates`` contains a template whose ``level`` matches, return
       its ``text`` (the problem-authored ground-truth phrasing).
    2. Otherwise return the built-in default for ``level`` from
       :data:`DEFAULT_HINT_FALLBACKS`.

    The function is total over :class:`HintLevel`: it always returns a non-empty
    string, so callers never have to handle a "no hint available" case.

    Parameters
    ----------
    level:
        The hint level to produce fallback text for.
    hint_templates:
        Optional seed templates from the problem. When several templates share a
        level, the first match wins (deterministic on input order).
    """

    if hint_templates is not None:
        for template in hint_templates:
            if template.level == level:
                return template.text

    return DEFAULT_HINT_FALLBACKS[level]


def unclear_open_ended_fallback() -> str:
    """Return the gentle clarifying prompt for a failed open-ended evaluation.

    Returned alongside an ``UNCLEAR`` evaluation when the AI Module cannot grade
    an open-ended response (provider timeout or validation failure), per Req 16.4.
    """

    return UNCLEAR_FALLBACK_PROMPT
