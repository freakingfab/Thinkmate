"""A deterministic, dependency-free ``LlmProvider`` for tests and local runs.

:class:`StubLlmProvider` exists to prove the boundary works: because it satisfies
:class:`~app.ai_module.llm.provider.LlmProvider` structurally, swapping it in for
a real vendor client requires no change to any learning strategy (Req 16.3). It
performs no network I/O and is fully deterministic, so tests stay fast and
repeatable.

Two modes cover the common testing needs:

* *canned* — return a fixed response for every prompt (the default), optionally
  cycling through a list of scripted responses in order.
* *echo* — return a response derived from the prompt text, useful for asserting
  that the assembled prompt reached the provider intact.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.ai_module.llm.provider import StructuredPrompt

__all__ = ["StubLlmProvider"]

_DEFAULT_CANNED_RESPONSE = "This is a stub hint. What do you think the next step is?"


class StubLlmProvider:
    """A configurable, deterministic stand-in for a real ``LlmProvider``.

    Parameters
    ----------
    responses:
        Either a single canned string returned for every call, or a sequence of
        strings returned in order (cycling back to the start once exhausted).
        Defaults to a single neutral hint-shaped response.
    echo:
        When ``True``, ignore ``responses`` and return a response derived from
        the incoming prompt text instead — handy for verifying prompt assembly.

    The class intentionally does *not* inherit from ``LlmProvider``; it conforms
    structurally, which is exactly the swap-ability the Protocol is meant to
    guarantee. It also records every prompt it received in :attr:`calls` so tests
    can assert on ordering and content.
    """

    def __init__(
        self,
        responses: str | Sequence[str] | None = None,
        *,
        echo: bool = False,
    ) -> None:
        if responses is None:
            self._responses: list[str] = [_DEFAULT_CANNED_RESPONSE]
        elif isinstance(responses, str):
            self._responses = [responses]
        else:
            self._responses = list(responses)
            if not self._responses:
                self._responses = [_DEFAULT_CANNED_RESPONSE]

        self._echo = echo
        self._index = 0
        self.calls: list[StructuredPrompt] = []

    def complete(self, prompt: StructuredPrompt) -> str:
        """Return a deterministic completion for ``prompt``.

        Records the prompt, then returns either an echo of the prompt text or the
        next canned response (cycling through the configured list).
        """

        self.calls.append(prompt)

        if self._echo:
            return f"ECHO: {prompt.text}"

        response = self._responses[self._index % len(self._responses)]
        self._index += 1
        return response

    @property
    def call_count(self) -> int:
        """How many times :meth:`complete` has been invoked."""

        return len(self.calls)
