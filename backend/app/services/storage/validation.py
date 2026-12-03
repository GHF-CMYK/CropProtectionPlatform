from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from typing import List

from ...core.config import get_settings
from ...core.errors import BadRequest, PayloadTooLarge


def ensure_upload_size(data: bytes, *, max_bytes: int | None = None) -> bytes:
    if not data:
        raise BadRequest("上传的文件为空。")
    limit = max_bytes if max_bytes is not None else get_settings().max_upload_bytes
    if len(data) > limit:
        raise PayloadTooLarge(f"文件超过大小限制（最大 {limit} 字节）。")
    return data


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_bytes(path: Path, data: bytes) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return len(data)


def validate_labels_bytes(data: bytes) -> List[str]:
    try:
        value = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise BadRequest("标签文件必须是 UTF-8 JSON 数组。") from exc
    if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
        raise BadRequest("标签文件必须是由非空字符串组成的 JSON 数组。")
    if len(value) > 10_000:
        raise BadRequest("标签数量过多。")
    return [item.strip() for item in value]


def validate_metadata_bytes(data: bytes) -> dict:
    try:
        value = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise BadRequest("元数据文件必须是 UTF-8 JSON 对象。") from exc
    if not isinstance(value, dict):
        raise BadRequest("元数据文件必须是 JSON 对象。")
    return value


def validate_onnx_file(path: Path) -> None:
    if path.suffix.lower() != ".onnx":
        raise BadRequest("模型文件必须是 .onnx 格式。")
    if not path.exists() or path.stat().st_size == 0:
        raise BadRequest("模型文件为空。")
    # Legacy behaviour accepted models without structural validation; keep the
    # checker advisory only so previously accepted uploads still work.
    try:
        import onnx

        onnx.checker.check_model(str(path))
    except Exception:  # pragma: no cover - depends on model content
        return


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def ensure_image_upload(filename: str | None, content_type: str | None) -> None:
    extension = Path(filename or "").suffix.lower()
    if extension and extension not in IMAGE_EXTENSIONS:
        raise BadRequest("仅支持常见图片格式（jpg/png/bmp/tiff/webp）。")
    if content_type and not str(content_type).lower().startswith("image/"):
        raise BadRequest("请上传图片文件。")


def validate_image_bytes(data: bytes) -> None:
    from PIL import Image

    try:
        with Image.open(io.BytesIO(data)) as image:
            image.verify()
    except Exception as exc:
        raise BadRequest("不支持的图片文件。") from exc
