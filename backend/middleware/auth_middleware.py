"""
JWT verification is implemented as a FastAPI dependency (`deps.get_current_user`)
rather than global middleware so routes can explicitly mark public vs protected.

This module re-exports the dependency for discoverability.
"""
from deps import get_current_user

__all__ = ["get_current_user"]
