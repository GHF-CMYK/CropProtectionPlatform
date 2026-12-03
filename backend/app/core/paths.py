"""Safe path helpers shared by storage adapters."""

from __future__ import annotations

from pathlib import Path

from .errors import Forbidden, ValidationFailed


def safe_segment(value: str, *, label: str = "名称", max_length: int = 255) -> str:
    text = str(value or "").strip()
    if not text:
        raise ValidationFailed(f"{label}不能为空。")
    if len(text) > max_length:
        raise ValidationFailed(f"{label}过长（最多 {max_length} 个字符）。")
    if text in {".", ".."} or "/" in text or "\\" in text or "\x00" in text:
        raise ValidationFailed(f"{label}包含非法字符。")
    return text


def ensure_within(root: Path, candidate: Path) -> Path:
    root_resolved = root.resolve()
    candidate_resolved = candidate.resolve()
    if candidate_resolved != root_resolved and root_resolved not in candidate_resolved.parents:
        raise Forbidden("路径越界访问。")
    return candidate_resolved


def safe_join(root: Path, *parts: str) -> Path:
    target = root
    for part in parts:
        target = target / safe_segment(part)
    return ensure_within(root, target)
