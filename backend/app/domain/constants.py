"""Domain-wide constants shared across models and data carriers.

Kept in a dedicated, dependency-free module so both persisted/API models
(``ChildProfile``) and API request carriers (``CreateChildProfileRequest``) can
enforce the same rules without duplicating the source of truth.
"""

from __future__ import annotations

# The three subjects the MVP supports. ``ChildProfile.preferred_subjects`` and
# the create-profile request both validate against this allowlist (Req 2.3).
ALLOWED_SUBJECTS: frozenset[str] = frozenset({"Mathematics", "Science", "Logic"})

# Inclusive child age bounds (Req 2.2).
MIN_CHILD_AGE: int = 8
MAX_CHILD_AGE: int = 12

__all__ = ["ALLOWED_SUBJECTS", "MIN_CHILD_AGE", "MAX_CHILD_AGE"]
