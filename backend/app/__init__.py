"""Plant disease platform application package.

`app` and `create_app` are exposed lazily so importing submodules
(e.g. during Alembic runs) does not construct the FastAPI application.
"""

from __future__ import annotations

from typing import Any

__all__ = ["app", "create_app"]


def __getattr__(name: str) -> Any:
    if name in __all__:
        from .main import app, create_app

        return {"app": app, "create_app": create_app}[name]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
