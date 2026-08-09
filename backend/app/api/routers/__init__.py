"""Resource routers for the Learning Engine HTTP surface.

One router per resource keeps the transport boundary modular and mirrors the
design's API contract grouping:

* :mod:`app.api.routers.parents` — registration and login (public).
* :mod:`app.api.routers.children` — child profile create/list/select (parent-auth).
* :mod:`app.api.routers.sessions` — the learning loop endpoints (parent-auth),
  plus the Explore Q&A endpoint.
* :mod:`app.api.routers.ai` — the isolated AI Module capability endpoints under
  the ``/ai`` prefix (parent-auth), kept separable so the AI Engine could later
  run as its own FastAPI app.
* :mod:`app.api.routers.dashboard` — the parent dashboard aggregate
  (``GET /api/parents/{id}/dashboard``, parent-auth).

:func:`app.main.create_app` mounts each router.
"""

from app.api.routers.ai import router as ai_router
from app.api.routers.children import router as children_router
from app.api.routers.dashboard import router as dashboard_router
from app.api.routers.parents import router as parents_router
from app.api.routers.sessions import router as sessions_router

__all__ = [
    "parents_router",
    "children_router",
    "sessions_router",
    "ai_router",
    "dashboard_router",
]
