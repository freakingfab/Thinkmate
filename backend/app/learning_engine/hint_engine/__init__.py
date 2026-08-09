"""Hint Engine domain — the most important backend component.

Responsibility: deterministically decide the assistance level (H0-H4) from
session state. It selects *strategy*, never language. It guarantees monotonic,
bounded escalation (H0 -> H4, never regressing within a problem), short-circuits
on correct answers (the caller celebrates), and escalates to H4 after repeated
failures (Exception_2).

Public API:

* :class:`HintEngine` — concrete engine implementing ``select_hint_level`` and
  ``build_hint_prompt_context``.
* :class:`HintEngineProtocol` — structural interface the Learning Service depends on.
* :class:`HintPromptContext` — structured context handed to the AI Module for phrasing.
"""

from .engine import HintEngine
from .prompt_context import (
    DEFAULT_OBJECTIVE,
    NO_ANSWER_RULE,
    RELAXED_RULE,
    HintPromptContext,
)
from .protocols import HintEngineProtocol

__all__ = [
    "HintEngine",
    "HintEngineProtocol",
    "HintPromptContext",
    "DEFAULT_OBJECTIVE",
    "NO_ANSWER_RULE",
    "RELAXED_RULE",
]
