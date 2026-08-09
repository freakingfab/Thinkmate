"""HTTP API layer for the ThinkMate backend.

This package is the thin transport boundary in front of the deterministic
Learning Engine. It owns only wire concerns — routing, request/response shapes,
authentication extraction, and mapping domain errors onto HTTP status codes —
and delegates every decision to the ``learning_engine`` services underneath.

Structure:

* :mod:`app.api.deps` — FastAPI dependencies (DB session, parent auth, service
  construction).
* :mod:`app.api.errors` — domain-exception → HTTP-status mapping, registered as
  application exception handlers.
* :mod:`app.api.routers` — one router module per resource (parents, children,
  sessions), assembled into the app by :func:`app.main.create_app`.
"""
