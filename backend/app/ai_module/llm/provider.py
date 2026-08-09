"""The provider-agnostic LLM boundary: ``StructuredPrompt`` + ``LlmProvider``.

This module is the single seam between the AI Module and whatever language model
sits underneath it (Req 16.1). It deliberately imports **no** vendor SDK: a
concrete provider adapts this contract to a specific backend elsewhere, so the
model can be replaced without changing any learning strategy (Req 16.3).

Two things live here:

* :class:`StructuredPrompt` — a frozen carrier holding the already-assembled
  prompt text plus the minimal metadata a provider (or the response validator)
  might need: the target :class:`HintLevel` and the system rules. It never
  carries the problem's canonical answer, so a provider can never leak it.
* :class:`LlmProvider` — a :class:`typing.Protocol` with a single
  ``complete(prompt) -> str`` method. Anything with a matching ``complete``
  satisfies it structurally; no base class or registration is required.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from app.domain.enums import HintLevel

__all__ = ["StructuredPrompt", "LlmProvider"]


@dataclass(frozen=True)
class StructuredPrompt:
    """A provider-neutral, fully-assembled prompt handed to an ``LlmProvider``.

    The carrier is intentionally small and vendor-free. It holds the assembled
    ``text`` (system + context + task, already stitched together by the AI
    Module) and just enough metadata for a provider or downstream validator to
    behave correctly:

    * ``hint_level`` — the level this generation targets. Below
      :attr:`~app.domain.enums.HintLevel.H4_GUIDED_SOLUTION` the final answer
      must never appear in the output; response validation uses this.
    * ``system_rules`` — the ordered guardrail lines (educational-only scope,
      "do not reveal the final answer" for levels < H4, no dependency/advertising
      framing). Kept as data so they are inspectable and testable.
    * ``metadata`` — an open, string-keyed bag for non-sensitive routing hints
      (e.g. subject/topic). By construction it must never contain the canonical
      answer; keeping the carrier answer-free is what lets the boundary stay safe.

    The dataclass is ``frozen`` so a prompt cannot be mutated after assembly.
    """

    text: str
    hint_level: HintLevel | None = None
    system_rules: tuple[str, ...] = ()
    metadata: dict[str, str] = field(default_factory=dict)

    @property
    def reveals_answer_allowed(self) -> bool:
        """Whether this prompt is permitted to reveal the final answer.

        Only the guided-solution level (H4) may contain the answer; every
        gentler level must withhold it. Returns ``False`` when ``hint_level`` is
        unset, defaulting to the safer, answer-withholding behavior.
        """

        return self.hint_level == HintLevel.H4_GUIDED_SOLUTION


@runtime_checkable
class LlmProvider(Protocol):
    """The one contract the AI Module depends on to reach a language model.

    A provider is any object exposing ``complete(prompt) -> str``. Because this
    is a :func:`~typing.runtime_checkable` :class:`~typing.Protocol`, conformance
    is structural: a stub, a fake, or a real vendor client all satisfy it without
    inheritance. This is the mechanism behind Req 16.1 (LLM accessed only through
    a provider-agnostic interface) and Req 16.3 (the model can be swapped without
    changing learning strategy).

    Implementations should be synchronous and return the raw model completion as
    a string; safety filtering and response validation happen around the call in
    the AI Module, not inside the provider.
    """

    def complete(self, prompt: StructuredPrompt) -> str:
        """Return the model's raw completion for ``prompt`` as a string."""
        ...
