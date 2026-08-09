"""Transport schemas for the isolated AI Module HTTP surface.

These Pydantic request/response shapes are kept in their own package, separate
from the core domain DTOs in :mod:`app.domain.dto`, because the AI Module is an
isolated, replaceable service: its wire contract should be able to evolve (or be
lifted into a standalone FastAPI app) without disturbing the Learning Engine's
transport shapes.

* :mod:`app.api.schemas.ai` — request/response models for the four AI Module
  endpoints (``/ai/intent``, ``/ai/hints``, ``/ai/evaluate``,
  ``/ai/evaluate-explanation``).
"""
