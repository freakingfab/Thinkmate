"""ThinkMate backend.

Top-level package containing two cleanly separated concerns:

* :mod:`app.learning_engine` — deterministic pedagogical core (the product).
* :mod:`app.ai_module` — isolated, provider-agnostic natural-language layer.

Shared vocabulary lives in :mod:`app.domain`. The AI Module may depend on the
Learning Engine's contracts, but never the reverse.
"""

__version__ = "0.1.0"
