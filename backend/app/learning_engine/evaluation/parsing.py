"""Answer parsing helpers for deterministic grading.

This module converts a normalized child response (see :mod:`no_attempt`) into a
*comparable value*:

* :func:`parse_number` — parses integers, decimals, and simple fractions
  (``"3/4"``) into a :class:`fractions.Fraction`, returning ``None`` when the
  text is not a recognizable number.
* :func:`extract_choice_label` — pulls a multiple-choice label (``A``–``Z``)
  out of responses like ``"B"``, ``"a)"``, or ``"the answer is c"``, returning
  ``None`` when no single unambiguous label is present.

Parsing is intentionally isolated from the evaluator so it can be exhaustively
unit/property tested on its own. Returning ``None`` (rather than raising) lets
the evaluator map unparseable input to ``UNCLEAR`` cleanly.
"""

from __future__ import annotations

import re
from fractions import Fraction

__all__ = ["parse_number", "extract_choice_label"]


# A signed integer or decimal, e.g. "40", "-3", "3.5", ".5", "12.".
_DECIMAL_RE = re.compile(r"^[+-]?(?:\d+\.?\d*|\.\d+)$")
# A simple fraction "a/b" with optional sign on the numerator, e.g. "3/4", "-1/2".
_FRACTION_RE = re.compile(r"^([+-]?\d+)\s*/\s*(\d+)$")

# Matches an isolated choice label optionally followed by ) . : - , e.g.
# "b", "a)", "c.". Anchored so it only fires on a lone label token.
_LONE_LABEL_RE = re.compile(r"^([a-z])[).:\-]?$")
# Matches a label introduced by an "answer is"/"option"/"choice" lead-in, e.g.
# "the answer is b", "option c", "answer d".
_LEADIN_LABEL_RE = re.compile(
    r"(?:answer|option|choice|letter)\s*(?:is\s*)?[:\-]?\s*([a-z])\b"
)


def parse_number(text: str) -> Fraction | None:
    """Parse ``text`` into an exact :class:`~fractions.Fraction`.

    Supports integers (``"40"``), decimals (``"3.5"``, ``".5"``), and simple
    fractions (``"3/4"``, ``"-1/2"``). Returns ``None`` when the text is empty,
    contains extra words, has a zero denominator, or is otherwise not a plain
    number. Using ``Fraction`` keeps comparisons exact so ``"0.5" == "1/2"``.
    """

    if text is None:
        return None
    candidate = text.strip()
    if candidate == "":
        return None

    fraction_match = _FRACTION_RE.match(candidate)
    if fraction_match:
        numerator = int(fraction_match.group(1))
        denominator = int(fraction_match.group(2))
        if denominator == 0:
            return None
        return Fraction(numerator, denominator)

    if _DECIMAL_RE.match(candidate):
        # A bare sign or bare "." slips through the alternation guards below.
        if candidate in {"+", "-", ".", "+.", "-."}:
            return None
        return Fraction(candidate)

    return None


def extract_choice_label(text: str) -> str | None:
    """Extract an uppercase multiple-choice label (``A``–``Z``) from ``text``.

    Handles a lone label (``"b"``), a label with trailing punctuation
    (``"a)"``, ``"c."``), and a lead-in phrase (``"the answer is b"``,
    ``"option c"``). Returns the label uppercased, or ``None`` when no single
    unambiguous label can be found. Assumes ``text`` is already normalized.
    """

    if text is None:
        return None
    candidate = text.strip()
    if candidate == "":
        return None

    lone_match = _LONE_LABEL_RE.match(candidate)
    if lone_match:
        return lone_match.group(1).upper()

    leadin_match = _LEADIN_LABEL_RE.search(candidate)
    if leadin_match:
        return leadin_match.group(1).upper()

    return None
