"""Infrastructure layer for ThinkMate.

Adapters and technical concerns that sit *beneath* the domain: database
persistence, and (later) external providers. Nothing in ``app.domain`` may import
from here; dependencies flow inward toward the domain, never outward.
"""
