"""Database engine factory.

The main application database is MySQL (PyMySQL driver). SQLite remains
supported so the legacy-import tooling and tests can still open local files.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine, make_url


def url_for(path: Path) -> str:
    """Build a SQLite URL for a local file (legacy import/testing only)."""
    return f"sqlite+pysqlite:///{path.as_posix()}"


@lru_cache(maxsize=8)
def build_engine(
    database_url: str,
    connect_timeout: int = 30,
    echo: bool = False,
) -> Engine:
    url = make_url(database_url)
    backend = url.get_backend_name()

    if backend == "mysql":
        if "charset" not in url.query:
            url = url.update_query_dict({"charset": "utf8mb4"})
        return create_engine(
            url,
            future=True,
            echo=echo,
            pool_pre_ping=True,
            pool_recycle=1800,
            pool_size=10,
            max_overflow=20,
            connect_args={
                "connect_timeout": connect_timeout,
                "read_timeout": 60,
                "write_timeout": 60,
            },
        )

    if backend == "sqlite":
        database = url.database
        if database and database != ":memory:":
            Path(database).parent.mkdir(parents=True, exist_ok=True)
        engine = create_engine(
            url,
            future=True,
            echo=echo,
            pool_pre_ping=True,
            connect_args={"check_same_thread": False, "timeout": 30},
        )

        @event.listens_for(engine, "connect")
        def _set_pragmas(dbapi_connection, _record):  # noqa: ANN001
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            if database and database != ":memory:":
                cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA synchronous=NORMAL")
            cursor.execute("PRAGMA busy_timeout=5000")
            cursor.close()

        return engine

    return create_engine(
        url,
        future=True,
        echo=echo,
        pool_pre_ping=True,
        connect_args={"connect_timeout": connect_timeout},
    )


def clear_engine_cache() -> None:
    build_engine.cache_clear()
