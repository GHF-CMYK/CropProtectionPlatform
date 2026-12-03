from __future__ import annotations

import ast
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from ...core.config import get_settings


def safe_script_stem(name: Optional[str], fallback: str = "augmentation_algorithm") -> str:
    raw = re.sub(r"[^A-Za-z0-9._-]+", "_", str(name or "").strip())
    raw = re.sub(r"\.py$", "", raw, flags=re.IGNORECASE)
    raw = raw.strip("._")
    if raw:
        return raw
    fallback_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", fallback).strip("._")
    return fallback_stem or "augmentation_algorithm"


def algorithms_dir() -> Path:
    directory = get_settings().augmentation_algorithms_dir
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def builtin_script_path() -> Path:
    return get_settings().augment_script_path


def read_active_override() -> Optional[str]:
    record = get_settings().active_augmentation_script_record
    if not record.exists():
        return None
    try:
        value = record.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return Path(value).name if value else None


def write_active_override(script_name: str) -> None:
    record = get_settings().active_augmentation_script_record
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(Path(script_name).name, encoding="utf-8")


def clear_active_override() -> None:
    record = get_settings().active_augmentation_script_record
    record.unlink(missing_ok=True)


def unique_target(desired_stem: str) -> Path:
    directory = algorithms_dir()
    stem = safe_script_stem(desired_stem)
    target = directory / f"{stem}.py"
    counter = 1
    while target.exists():
        target = directory / f"{stem}_{counter}.py"
        counter += 1
    return target


def list_managed_paths() -> List[Path]:
    directory = algorithms_dir()
    return sorted(
        [
            path
            for path in directory.glob("*.py")
            if path.is_file() and path.stat().st_size > 0
        ],
        key=lambda item: item.name.lower(),
    )


def metadata_path(script_path: Path) -> Path:
    return script_path.with_suffix(".meta.json")


def normalize_metadata(raw: Optional[Dict[str, object]], script_path: Path) -> Dict[str, object]:
    value = raw or {}
    dataset_types = [
        str(item).strip() for item in value.get("dataset_types", []) if str(item).strip()
    ]
    return {
        "display_name": str(value.get("display_name") or script_path.stem).strip()
        or script_path.stem,
        "version": str(value.get("version") or "").strip() or None,
        "description": str(value.get("description") or "").strip() or None,
        "dataset_types": dataset_types,
        "author": str(value.get("author") or "").strip() or None,
    }


def extract_docstring(script_path: Path) -> Optional[str]:
    try:
        source = script_path.read_text(encoding="utf-8")
        module = ast.parse(source)
    except (OSError, SyntaxError, ValueError):
        return None
    docstring = ast.get_docstring(module)
    if not docstring:
        return None
    normalized = re.sub(r"\s+", " ", docstring).strip()
    return normalized or None


def read_metadata(script_path: Path) -> Dict[str, object]:
    path = metadata_path(script_path)
    raw: Dict[str, object] = {}
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                raw = loaded
        except (OSError, ValueError):
            raw = {}
    normalized = normalize_metadata(raw, script_path)
    if not normalized.get("description"):
        normalized["description"] = extract_docstring(script_path)
    return normalized


def write_metadata(script_path: Path, metadata: Optional[Dict[str, object]]) -> None:
    normalized = normalize_metadata(metadata, script_path)
    metadata_path(script_path).write_text(
        json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def active_script_path() -> Path:
    override = read_active_override()
    if override:
        candidate = algorithms_dir() / Path(override).name
        if candidate.exists():
            return candidate
        clear_active_override()
    return builtin_script_path()


def format_timestamp(path: Path) -> Optional[str]:
    if not path.exists():
        return None
    return datetime.fromtimestamp(path.stat().st_mtime).astimezone().isoformat(
        timespec="seconds"
    )
