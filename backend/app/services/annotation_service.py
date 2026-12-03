from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image
from sqlalchemy.orm import Session

from ..core.errors import BadRequest, NotFound
from ..db.models import User
from ..schemas.datasets import (
    AnnotationSaveData,
    AnnotationSourceImageDetailData,
)
from . import dataset_service
from .knowledge_base_service import build_knowledge_service
from .storage import dataset_store

SVG_TYPES = {"image/svg+xml"}


def ensure_image_content_type(content_type: Optional[str]) -> None:
    normalized = str(content_type or "").strip().lower()
    if not normalized or not normalized.startswith("image/"):
        raise BadRequest("当前只支持上传图片文件。")
    if normalized in SVG_TYPES:
        raise BadRequest("当前暂不支持 SVG 图片，请改用 PNG、JPG、BMP、TIFF 或 WebP。")


def _unique_source_path(layout: Dict[str, Path], filename: str) -> Path:
    safe_name = Path(filename or "").name
    extension = Path(safe_name).suffix.lower()
    if extension not in dataset_store.IMG_EXTS:
        extension = ".jpg"
    stem = dataset_store.safe_annotation_stem(safe_name or "annotation_image")
    image_path = layout["images_raw"] / f"{stem}{extension}"
    counter = 1
    while image_path.exists():
        image_path = layout["images_raw"] / f"{stem}_{counter}{extension}"
        counter += 1
    return image_path


def _save_image(image: Image.Image, path: Path) -> None:
    extension = path.suffix.lower()
    if extension in {".jpg", ".jpeg"}:
        image.convert("RGB").save(path, format="JPEG", quality=95)
    elif extension == ".png":
        image.save(path, format="PNG")
    elif extension == ".bmp":
        image.save(path, format="BMP")
    elif extension in {".tif", ".tiff"}:
        image.save(path, format="TIFF")
    else:
        image.save(path, format="WEBP", quality=95)


def import_source_images(
    db: Session,
    dataset_name: Optional[str],
    user: User,
    items: List[Tuple[str, Optional[str], bytes]],
) -> Tuple[str, int]:
    key, classes, layout = dataset_service.load_classes(
        db, dataset_name, user, require_write=True
    )
    dataset_store.ensure_structure(key, classes)

    imported = 0
    for filename, content_type, data in items:
        ensure_image_content_type(content_type)
        if not data:
            raise BadRequest(f"上传的图片为空：{Path(filename or '').name or '未命名图片'}")
        try:
            image = Image.open(BytesIO(data))
            image.load()
        except Exception as exc:
            raise BadRequest(f"上传的图片无效：{Path(filename or '').name or '未命名图片'}") from exc

        image_path = _unique_source_path(layout, filename or "annotation_image.jpg")
        _save_image(image, image_path)
        imported += 1
    return key, imported


def parse_annotations(raw_annotations: str) -> List[dict]:
    try:
        payload = json.loads(raw_annotations)
    except json.JSONDecodeError as exc:
        raise BadRequest("标注数据必须是合法的 JSON。") from exc
    if not isinstance(payload, list):
        raise BadRequest("标注数据必须是数组。")

    parsed: List[dict] = []
    for index, item in enumerate(payload):
        if not isinstance(item, dict):
            raise BadRequest(f"第 {index + 1} 个标注项必须是对象。")
        label = str(item.get("label") or "").strip()
        if not label:
            raise BadRequest(f"第 {index + 1} 个标注项缺少类别名称。")
        try:
            x1 = float(item.get("x1"))
            y1 = float(item.get("y1"))
            x2 = float(item.get("x2"))
            y2 = float(item.get("y2"))
        except (TypeError, ValueError) as exc:
            raise BadRequest(f"第 {index + 1} 个标注项包含无效坐标。") from exc
        parsed.append(
            {
                "label": label,
                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2,
                "source": str(item.get("source") or "manual"),
            }
        )
    return parsed


def save_annotation_files(
    db: Session,
    filename: str,
    image_bytes: bytes,
    annotations: List[dict],
    dataset_name: Optional[str],
    user: User,
    source_filename: Optional[str] = None,
) -> AnnotationSaveData:
    key, classes, layout = dataset_service.load_classes(
        db, dataset_name, user, require_write=True
    )
    class_to_index = {label: index for index, label in enumerate(classes)}

    try:
        image = Image.open(BytesIO(image_bytes))
        image.load()
    except Exception as exc:
        raise BadRequest("上传的标注图片无效。") from exc

    width, height = image.size
    if width <= 0 or height <= 0:
        raise BadRequest("上传的标注图片尺寸无效。")

    extension = Path(filename or "annotation_image.jpg").suffix.lower()
    raw_image_path: Optional[Path] = None
    raw_label_path: Optional[Path] = None

    if source_filename:
        source_basename = Path(source_filename).name
        if not source_basename:
            raise BadRequest("待覆盖的原始图片文件名无效。")
        extension = Path(source_basename).suffix.lower() or extension
        raw_image_path = layout["images_raw"] / source_basename
        raw_label_path = layout["labels_raw"] / f"{Path(source_basename).stem}.txt"

    if extension not in {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}:
        extension = ".jpg"

    if raw_image_path is None or raw_label_path is None:
        stem = dataset_store.safe_annotation_stem(filename)
        raw_image_path = layout["images_raw"] / f"{stem}{extension}"
        raw_label_path = layout["labels_raw"] / f"{stem}.txt"
        counter = 1
        while raw_image_path.exists() or raw_label_path.exists():
            raw_image_path = layout["images_raw"] / f"{stem}_{counter}{extension}"
            raw_label_path = layout["labels_raw"] / f"{stem}_{counter}.txt"
            counter += 1

    yolo_lines: List[str] = []
    saved_classes: List[str] = []
    for index, annotation in enumerate(annotations):
        label = annotation["label"]
        if label not in class_to_index:
            raise BadRequest(f"当前数据集（{key}）中不存在该标注类别：{label}")

        left = max(0.0, min(annotation["x1"], annotation["x2"]))
        top = max(0.0, min(annotation["y1"], annotation["y2"]))
        right = min(float(width), max(annotation["x1"], annotation["x2"]))
        bottom = min(float(height), max(annotation["y1"], annotation["y2"]))
        if right - left < 2 or bottom - top < 2:
            raise BadRequest(f"第 {index + 1} 个标注框过小，无法保存。")

        center_x = ((left + right) / 2.0) / width
        center_y = ((top + bottom) / 2.0) / height
        box_width = (right - left) / width
        box_height = (bottom - top) / height
        yolo_lines.append(
            f"{class_to_index[label]} {center_x:.6f} {center_y:.6f} {box_width:.6f} {box_height:.6f}"
        )
        saved_classes.append(label)

    _save_image(image, raw_image_path)
    raw_label_path.write_text("\n".join(yolo_lines), encoding="utf-8")
    dataset_store.sync_raw_sample_into_split(layout, raw_image_path, raw_label_path)

    return AnnotationSaveData(
        dataset_name=key,
        filename=raw_image_path.name,
        image_path=str(raw_image_path),
        label_path=str(raw_label_path),
        annotation_count=len(yolo_lines),
        saved_classes=sorted(set(saved_classes)),
    )


def get_image_detail(
    db: Session,
    dataset_name: str,
    image_name: str,
    user: User,
) -> AnnotationSourceImageDetailData:
    key, classes, layout = dataset_service.load_classes(
        db, dataset_name, user, allow_auto_create=False
    )
    source_name = Path(image_name or "").name
    if not source_name:
        raise NotFound("原始图片不存在。")
    image_path = layout["images_raw"] / source_name
    if not image_path.exists() or not image_path.is_file():
        raise NotFound(f"原始图片不存在：{source_name}")

    label_path = layout["labels_raw"] / f"{image_path.stem}.txt"
    try:
        with Image.open(image_path) as image:
            width, height = image.size
    except Exception as exc:
        raise BadRequest(f"无法读取原始图片：{source_name}") from exc

    annotations = dataset_store.read_boxes(label_path, classes, width, height)
    return AnnotationSourceImageDetailData(
        dataset_name=key,
        image_name=image_path.name,
        has_annotation=label_path.exists(),
        annotation_count=len(annotations),
        image_path=str(image_path),
        label_path=str(label_path),
        annotations=annotations,
    )


def delete_source_image(
    db: Session,
    dataset_name: str,
    image_name: str,
    user: User,
) -> str:
    key = dataset_service.ensure_write_access(db, dataset_name, user, allow_auto_create=False)
    layout = dataset_store.structure(key)
    source_name = Path(image_name or "").name
    if not source_name:
        raise NotFound("原始图片不存在。")
    image_path = layout["images_raw"] / source_name
    if not image_path.exists() or not image_path.is_file():
        raise NotFound(f"原始图片不存在：{source_name}")

    for path in dataset_store.find_sample_paths_by_stem(layout, image_path.stem):
        path.unlink(missing_ok=True)
    return key


def append_class(
    db: Session,
    dataset_name: Optional[str],
    user: User,
    class_name: str,
) -> Tuple[str, str, bool]:
    key, classes, _ = dataset_service.load_classes(db, dataset_name, user, require_write=True)
    normalized = dataset_store.normalize_class_name(class_name)
    created = False
    if normalized not in classes:
        classes.append(normalized)
        dataset_store.ensure_structure(key, classes)
        created = True
    return key, normalized, created


def delete_class(
    db: Session,
    dataset_name: Optional[str],
    user: User,
    class_name: str,
) -> Tuple[str, str]:
    key, classes, layout = dataset_service.load_classes(db, dataset_name, user, require_write=True)
    normalized = dataset_store.normalize_class_name(class_name)
    if normalized not in classes:
        raise BadRequest(f"数据集 {key} 中不存在该类别：{normalized}")
    if len(classes) <= 1:
        raise BadRequest("数据集中至少要保留一个类别。")

    deleted_index = classes.index(normalized)
    dataset_store.rewrite_labels_after_class_delete(layout, deleted_index)
    next_classes = [item for index, item in enumerate(classes) if index != deleted_index]
    dataset_store.ensure_structure(key, next_classes)
    build_knowledge_service(db).delete_annotation_class_advice(key, normalized)
    return key, normalized
