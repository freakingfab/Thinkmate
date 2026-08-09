"""Structural interface for the Hint Engine.

Expressed as a :class:`typing.Protocol` per the design's "Components and
Interfaces" convention, so the Learning Service can depend on the *shape* of a
hint engine without importing a concrete implementation. Kept separate from the
concrete :class:`~app.learning_engine.hint_engine.engine.HintEngine` so tests and
future variants can supply their own conforming implementation.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

from app.domain.enums import HintLevel

if TYPE_CHECKING:
    from app.domain.models.child import ChildProfile
    from app.domain.models.session import LearningSession
    from app.domain.value_objects import HintSelectionState

    from .prompt_context import HintPromptContext

__all__ = ["HintEngineProtocol"]


@runtime_checkable
class HintEngineProtocol(Protocol):
    """Deterministic selection of assistance strategy from session state."""

    def select_hint_level(self, state: "HintSelectionState") -> HintLevel:
        """Return the assistance level (H0-H4) for the given session state."""
        ...

    def build_hint_prompt_context(
        self,
        session: "LearningSession",
        level: HintLevel,
        child: "ChildProfile | None" = ...,
    ) -> "HintPromptContext":
        """Build the structured context the AI Module phrases into a hint."""
        ...
