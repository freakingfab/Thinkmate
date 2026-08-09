"""LLM boundary sub-package — the provider-agnostic seam of the AI Module.

Everything the rest of the AI Module needs to reach (and swap) an underlying
language model lives here, and only here:

* :class:`StructuredPrompt` — the assembled, provider-neutral prompt carrier
  (prompt text + metadata such as ``hint_level`` and the system rules) that is
  handed to a provider. It contains no vendor-specific fields.
* :class:`LlmProvider` — the ``complete(prompt) -> str`` Protocol that defines
  the *only* contract the AI Module depends on (Req 16.1). Concrete providers
  (a real vendor client, or the test stub) satisfy it structurally.
* :class:`StubLlmProvider` — a deterministic, dependency-free provider used in
  tests to prove the model can be swapped without touching core logic (Req 16.3).

No vendor SDKs are imported in this sub-package: the abstraction is the point.
"""

from app.ai_module.llm.provider import LlmProvider, StructuredPrompt
from app.ai_module.llm.stub import StubLlmProvider

__all__ = ["StructuredPrompt", "LlmProvider", "StubLlmProvider"]
