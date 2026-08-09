"""Learning Engine — the deterministic pedagogical core of ThinkMate.

This package owns **all** learning strategy and is pure, testable Python. It
never depends on :mod:`app.ai_module`; instead it defines the contracts the AI
Module implements and calls the AI Module only for natural-language phrasing and
open-ended evaluation, behind a provider-agnostic boundary.

Sub-packages (module boundaries established here; logic arrives in later tasks):

* :mod:`app.learning_engine.user` — parent auth, child profiles, authorization.
* :mod:`app.learning_engine.learning` — the session/attempt orchestration loop.
* :mod:`app.learning_engine.hint_engine` — deterministic hint-level selection.
* :mod:`app.learning_engine.evaluation` — deterministic-first answer evaluation.
"""
