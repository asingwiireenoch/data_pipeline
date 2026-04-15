"""
CORS is typically applied via Starlette CORSMiddleware in main.py.

This module documents allowed origins from settings for reuse and future
custom preflight handling.
"""
from config import get_settings


def allowed_origins() -> list[str]:
    return get_settings().cors_origin_list
