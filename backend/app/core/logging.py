"""Logging setup that never depends on the process working directory."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
_DATEFMT = "%Y-%m-%d %H:%M:%S"


def configure_logging(logs_dir: Path) -> None:
    logs_dir.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    if getattr(root, "_plant_configured", False):
        return

    root.setLevel(logging.INFO)
    formatter = logging.Formatter(_FORMAT, datefmt=_DATEFMT)

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)

    info_file = logging.FileHandler(logs_dir / "backend.out.log", encoding="utf-8")
    info_file.setFormatter(formatter)

    error_file = logging.FileHandler(logs_dir / "backend.err.log", encoding="utf-8")
    error_file.setLevel(logging.ERROR)
    error_file.setFormatter(formatter)

    root.handlers.clear()
    root.addHandler(console)
    root.addHandler(info_file)
    root.addHandler(error_file)

    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(logging.INFO)
    root._plant_configured = True  # type: ignore[attr-defined]
