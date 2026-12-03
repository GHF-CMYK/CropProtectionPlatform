"""Stable ASGI import target for deployment tooling.

Phase 6 cutover: `uvicorn backend.asgi:app` now serves the new layered
application in `backend.app`.
"""

try:
    from .app import app
except ImportError:
    from app import app
