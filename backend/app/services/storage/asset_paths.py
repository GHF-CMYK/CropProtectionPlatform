from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Optional

from ...core.ids import ulid
from ...core.paths import ensure_within


def new_asset_dir(models_root: Path) -> Path:
    directory = models_root / "assets" / ulid()
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def asset_dir(asset: Any) -> Optional[Path]:
    storage = getattr(asset, "storage_dir", None)
    return Path(storage) if storage else None


def onnx_path(asset: Any) -> Optional[Path]:
    directory = asset_dir(asset)
    if directory is None:
        return None
    return directory / asset.onnx_filename


def labels_path(asset: Any) -> Optional[Path]:
    directory = asset_dir(asset)
    if directory is None:
        return None
    return directory / asset.labels_filename


def meta_path(asset: Any) -> Optional[Path]:
    directory = asset_dir(asset)
    if directory is None:
        return None
    return directory / asset.meta_filename


def remove_asset_dir(asset: Any, models_root: Path) -> None:
    directory = asset_dir(asset)
    if directory is None:
        return
    try:
        resolved = ensure_within(models_root, directory)
    except Exception:
        return
    if resolved.exists() and resolved.is_dir():
        shutil.rmtree(resolved, ignore_errors=True)
