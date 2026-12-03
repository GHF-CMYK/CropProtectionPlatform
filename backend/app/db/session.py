"""Session factory and FastAPI dependency."""

from __future__ import annotations

from functools import lru_cache
from typing import Iterator

from sqlalchemy.orm import Session, sessionmaker

from ..core.config import get_settings
from .engine import build_engine


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    settings = get_settings()
    return sessionmaker(
        bind=build_engine(settings.database_url, settings.database_connect_timeout),
        autoflush=False,
        expire_on_commit=False,
        class_=Session,
    )


def get_db() -> Iterator[Session]:
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


def clear_session_cache() -> None:
    get_session_factory.cache_clear()
