"""Text normalization and no-attempt detection.

This module owns the *pre-grading* stage of deterministic evaluation: turning a
raw child response into a normalized form and deciding whether the child even
attempted the problem. It is deliberately kept separate from
``parsing`` (which extracts comparable values) and ``deterministic`` (which
grades) so each concern can be tested in isolation.

Per the design's ``deterministic_evaluate`` algorithm, non-attempts must be
detected *before* any grading: an empty response, "I don't know", or a hint
request all resolve to ``NO_ATTEMPT`` regardless of the problem kind.
"""

from __future__ import annotations

import re

__all__ = ["normalize", "is_empty", "matches_no_attempt_phrase"]


# Phrases that signal the child did not genuinely attempt the problem. These are
# matched against the normalized (lowercased, whitespace-collapsed, terminal
# punctuation stripped) response. Kept as a module-level constant so the set is
# easy to extend and independently testable.
_NO_ATTEMPT_PHRASES: frozenset[str] = frozenset(
    {
        # "I don't know" family
        "i dont know",
        "i do not know",
        "idk",
        "dont know",
        "do not know",
        "no idea",
        "not sure",
        "im not sure",
        "i am not sure",
        "no clue",
        # explicit hint / help / answer requests
        "help",
        "help me",
        "hint",
        "give me a hint",
        "can i have a hint",
        "i need a hint",
        "give me the answer",
        "just tell me",
        "tell me the answer",
        "what is the answer",
        "whats the answer",
        # giving up
        "i give up",
        "i cant",
        "i cannot",
        "i cant do this",
        "skip",
        "pass",
    }
)

# Substrings whose presence anywhere in the normalized response marks it a
# no-attempt, since children phrase these requests in many surrounding words
# (e.g. "umm can you please give me a hint here"). Kept minimal and specific to
# avoid false positives on genuine answers.
_NO_ATTEMPT_SUBSTRINGS: tuple[str, ...] = (
    "i dont know",
    "i do not know",
    "give me a hint",
    "need a hint",
    "tell me the answer",
    "give me the answer",
    "i give up",
)

# Collapses any run of whitespace to a single space.
_WHITESPACE_RE = re.compile(r"\s+")
# Strips punctuation for *phrase* comparison only. This is applied inside the
# no-attempt matcher, never in :func:`normalize`, because grading-sensitive
# characters (the ``.`` in ``"0.75"``, the ``/`` in ``"3/4"``) must survive
# normalization for the numeric parser to work.
_PUNCTUATION_RE = re.compile(r"[.!?,;:'\"()]+")


def normalize(response: str) -> str:
    """Normalize a raw child response: whitespace and case only.

    Lowercases and collapses internal/edge whitespace so ``" 40 "`` -> ``"40"``
    and ``"  I  DONT know "`` -> ``"i dont know"``. Punctuation is deliberately
    preserved so decimals (``"0.75"``) and fractions (``"3/4"``) reach the
    numeric parser intact; no-attempt phrase matching strips punctuation on its
    own. The result feeds both the matchers here and the parsers in
    :mod:`parsing`.
    """

    lowered = response.lower()
    collapsed = _WHITESPACE_RE.sub(" ", lowered).strip()
    return collapsed


def is_empty(normalized: str) -> bool:
    """Return ``True`` when the normalized response carries no content."""

    return normalized == ""


def matches_no_attempt_phrase(normalized: str) -> bool:
    """Return ``True`` when the normalized response is a non-attempt.

    Matches both exact phrases (``"idk"``) and embedded requests
    (``"can you give me a hint"``). Strips apostrophes/terminal punctuation
    locally (so ``"I don't know!"`` matches) without disturbing the caller's
    grading-sensitive normalized text. Assumes ``normalized`` has already been
    run through :func:`normalize`.
    """

    stripped = _PUNCTUATION_RE.sub("", normalized)
    stripped = _WHITESPACE_RE.sub(" ", stripped).strip()
    if stripped in _NO_ATTEMPT_PHRASES:
        return True
    return any(substring in stripped for substring in _NO_ATTEMPT_SUBSTRINGS)
