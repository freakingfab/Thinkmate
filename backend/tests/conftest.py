"""Shared pytest fixtures and Hypothesis configuration.

Property-based tests (pytest + Hypothesis) validate the design's correctness
properties. We register named Hypothesis profiles here so runs are reproducible
locally and can be tightened/loosened in CI without touching individual tests.
"""

from __future__ import annotations

import os

from hypothesis import HealthCheck, settings

# A default profile suited to local development: a modest example count and
# relaxed function-scoped-fixture health check so async/DB fixtures are usable.
settings.register_profile(
    "default",
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)

# A heavier profile for CI to explore more of the input space.
settings.register_profile(
    "ci",
    max_examples=500,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)

settings.load_profile(os.getenv("HYPOTHESIS_PROFILE", "default"))
