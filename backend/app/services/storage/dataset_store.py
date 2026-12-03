"""YOLO dataset storage helpers (layout, classes, splits, labels)."""

from __future__ import annotations

import json
import random
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

from ...core.config import get_settings
from ...core.errors import BadRequest
from ...schemas.datasets import AnnotationBoxItem, AnnotationSourceImageItem

IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}

ANNOTATION_CLASS_TEMPLATE_SPECS = (
    {"key": "blank", "label": "空白模板", "description": "从零开始搭建类别库，只保留当前数据集真正需要的标注类。", "prefixes": ()},
    {"key": "universal", "label": "通用病害库", "description": "完整基础病害类别，适合综合识别基线或混合作物数据集。", "prefixes": None},
    {"key": "apple", "label": "苹果病害", "description": "苹果叶片与病害检测类。", "prefixes": ("Apple",)},
    {"key": "corn", "label": "玉米病害", "description": "玉米叶片与病害检测类。", "prefixes": ("Corn",)},
    {"key": "tomato", "label": "番茄病害", "description": "番茄叶片与病害检测类。", "prefixes": ("Tomato",)},
    {"key": "potato", "label": "马铃薯病害", "description": "马铃薯叶片与病害检测类。", "prefixes": ("Potato",)},
    {"key": "grape", "label": "葡萄病害", "description": "葡萄叶片与病害检测类。", "prefixes": ("grape",)},
    {"key": "pepper", "label": "甜椒病害", "description": "甜椒叶片与病害检测类。", "prefixes": ("Bell_pepper",)},
    {"key": "soybean", "label": "大豆病害", "description": "大豆叶片与病害检测类。", "prefixes": ("Soybean", "Soyabean")},
    {"key": "berry", "label": "浆果作物", "description": "蓝莓、草莓、树莓等浆果作物病害类。", "prefixes": ("Blueberry", "Strawberry", "Raspberry")},
)


def safe_dataset_name(name: str | None) -> str:
    settings = get_settings()
    raw = str(name or "").strip()
    sanitized = re.sub(r'[<>:"/\\|?*]+', "_", raw)
    sanitized = re.sub(r"\s+", "_", sanitized).strip(" ._")
    return sanitized or settings.default_annotation_dataset_name


def normalize_class_name(name: str) -> str:
    normalized = re.sub(r"\s+", " ", str(name or "").strip())
    if not normalized:
        raise BadRequest("类别名称不能为空。")
    return normalized


def safe_annotation_stem(filename: str) -> str:
    stem = Path(filename or "annotation_image").stem
    sanitized = re.sub(r"[^A-Za-z0-9_-]+", "_", stem).strip("_")
    return sanitized or "annotation_image"


def dataset_root() -> Path:
    root = get_settings().annotation_datasets_root
    root.mkdir(parents=True, exist_ok=True)
    return root


def structure(dataset_key: str) -> Dict[str, Path]:
    directory = dataset_root() / dataset_key
    return {
        "dataset_key": Path(dataset_key),
        "dataset_dir": directory,
        "images_raw": directory / "images" / "raw",
        "labels_raw": directory / "labels" / "raw",
        "images_train": directory / "images" / "train",
        "labels_train": directory / "labels" / "train",
        "images_val": directory / "images" / "val",
        "labels_val": directory / "labels" / "val",
    }


def ensure_structure_at(
    dataset_key: str, directory: Path, classes: List[str]
) -> Tuple[str, Dict[str, Path]]:
    layout = {
        "dataset_key": Path(dataset_key),
        "dataset_dir": directory,
        "images_raw": directory / "images" / "raw",
        "labels_raw": directory / "labels" / "raw",
        "images_train": directory / "images" / "train",
        "labels_train": directory / "labels" / "train",
        "images_val": directory / "images" / "val",
        "labels_val": directory / "labels" / "val",
    }
    layout["dataset_dir"].mkdir(parents=True, exist_ok=True)
    for key in ("images_raw", "labels_raw", "images_train", "labels_train", "images_val", "labels_val"):
        layout[key].mkdir(parents=True, exist_ok=True)

    cleaned = [normalize_class_name(name) for name in classes]
    (layout["dataset_dir"] / "classes.txt").write_text("\n".join(cleaned), encoding="utf-8")
    names_yaml = "\n".join(f"  {index}: {name}" for index, name in enumerate(cleaned))
    dataset_yaml = (
        f"path: {layout['dataset_dir'].as_posix()}\n"
        "train: images/train\n"
        "val: images/val\n"
        "test: images/val\n"
        f"nc: {len(cleaned)}\n"
        "names:\n"
        f"{names_yaml}\n"
    )
    (layout["dataset_dir"] / "dataset.yaml").write_text(dataset_yaml, encoding="utf-8")
    return dataset_key, layout


def ensure_structure(dataset_key: str, classes: List[str]) -> Tuple[str, Dict[str, Path]]:
    return ensure_structure_at(dataset_key, structure(dataset_key)["dataset_dir"], classes)


def read_classes_file(dataset_key: str) -> List[str] | None:
    path = structure(dataset_key)["dataset_dir"] / "classes.txt"
    if not path.exists():
        return None
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_base_classes() -> List[str]:
    settings = get_settings()
    path = Path(settings.class_names_path)
    if not path.exists():
        raise RuntimeError(f"类别名称文件不存在：{path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise RuntimeError(f"类别名称文件格式无效：{path}") from exc
    if not isinstance(raw, list) or not all(isinstance(item, str) and item.strip() for item in raw):
        raise RuntimeError("类别名称文件必须是非空字符串数组。")
    return raw


def build_class_templates() -> List[dict]:
    base = list(dict.fromkeys(load_base_classes()))
    templates = []
    for spec in ANNOTATION_CLASS_TEMPLATE_SPECS:
        prefixes = spec["prefixes"]
        if prefixes is None:
            classes = base
        elif not prefixes:
            classes = []
        else:
            classes = [
                name
                for name in base
                if any(name.lower().startswith(str(prefix).lower()) for prefix in prefixes)
            ]
        templates.append(
            {
                "key": str(spec["key"]),
                "label": str(spec["label"]),
                "description": str(spec["description"]),
                "class_count": len(classes),
                "classes": classes,
            }
        )
    return templates


def get_class_template(template_key: str | None) -> dict | None:
    normalized = str(template_key or "").strip().lower()
    if not normalized:
        return None
    for template in build_class_templates():
        if template["key"] == normalized:
            return template
    return None


def detect_template_key(classes: List[str], templates: List[dict] | None = None) -> str:
    available = templates or build_class_templates()
    current = set(classes)
    if not current:
        return "blank"
    for template in available:
        if current == set(template["classes"]):
            return template["key"]
    focused = [
        template["key"]
        for template in available
        if template["key"] not in {"blank", "universal"}
        and current
        and current.issubset(set(template["classes"]))
    ]
    if len(focused) == 1:
        return focused[0]
    return "custom"


def list_images(directory: Path) -> List[Path]:
    if not directory.exists():
        return []
    return sorted(
        path for path in directory.iterdir() if path.is_file() and path.suffix.lower() in IMG_EXTS
    )


def clear_directory(directory: Path) -> None:
    if not directory.exists():
        directory.mkdir(parents=True, exist_ok=True)
        return
    for path in directory.iterdir():
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()


def collect_pairs(images_dir: Path, labels_dir: Path) -> List[Tuple[Path, Path]]:
    pairs = []
    for image_path in list_images(images_dir):
        label_path = labels_dir / f"{image_path.stem}.txt"
        if label_path.exists():
            pairs.append((image_path, label_path))
    return pairs


def count_raw_images(layout: Dict[str, Path]) -> int:
    return len(list_images(layout["images_raw"]))


def count_annotated_images(layout: Dict[str, Path]) -> int:
    return len(collect_pairs(layout["images_raw"], layout["labels_raw"]))


def count_available_pairs(layout: Dict[str, Path]) -> int:
    raw = collect_pairs(layout["images_raw"], layout["labels_raw"])
    if raw:
        return len(raw)
    return len(collect_pairs(layout["images_train"], layout["labels_train"]))


def read_boxes(label_path: Path, classes: List[str], width: int, height: int) -> List[AnnotationBoxItem]:
    if not label_path.exists() or width <= 0 or height <= 0:
        return []
    boxes: List[AnnotationBoxItem] = []
    for raw_line in label_path.read_text(encoding="utf-8").splitlines():
        parts = raw_line.strip().split()
        if len(parts) != 5:
            continue
        try:
            class_index = int(parts[0])
            center_x = float(parts[1]) * width
            center_y = float(parts[2]) * height
            box_width = float(parts[3]) * width
            box_height = float(parts[4]) * height
        except (TypeError, ValueError):
            continue
        if class_index < 0 or class_index >= len(classes):
            continue
        x1 = max(0.0, center_x - (box_width / 2.0))
        y1 = max(0.0, center_y - (box_height / 2.0))
        x2 = min(float(width), center_x + (box_width / 2.0))
        y2 = min(float(height), center_y + (box_height / 2.0))
        boxes.append(
            AnnotationBoxItem(label=classes[class_index], x1=x1, y1=y1, x2=x2, y2=y2, source="manual")
        )
    return boxes


def build_source_image_items(layout: Dict[str, Path]) -> List[AnnotationSourceImageItem]:
    items: List[AnnotationSourceImageItem] = []
    for image_path in list_images(layout["images_raw"]):
        label_path = layout["labels_raw"] / f"{image_path.stem}.txt"
        annotation_count = 0
        if label_path.exists():
            annotation_count = len(
                [line for line in label_path.read_text(encoding="utf-8").splitlines() if line.strip()]
            )
        updated_at = datetime.fromtimestamp(image_path.stat().st_mtime).astimezone().isoformat(timespec="seconds")
        items.append(
            AnnotationSourceImageItem(
                name=image_path.name,
                has_annotation=label_path.exists(),
                annotation_count=annotation_count,
                size_bytes=int(image_path.stat().st_size or 0),
                updated_at=updated_at,
            )
        )
    return items


def find_sample_paths_by_stem(layout: Dict[str, Path], image_stem: str) -> List[Path]:
    paths: List[Path] = []
    partitions = (
        ("images_raw", "labels_raw"),
        ("images_train", "labels_train"),
        ("images_val", "labels_val"),
    )
    for image_key, label_key in partitions:
        for image_path in list_images(layout[image_key]):
            if image_path.stem == image_stem:
                paths.append(image_path)
                paths.append(layout[label_key] / f"{image_path.stem}.txt")
        paths.append(layout[label_key] / f"{image_stem}.txt")
    return list(dict.fromkeys(paths))


def sync_raw_sample_into_split(layout: Dict[str, Path], raw_image: Path, raw_label: Path) -> None:
    train_image = layout["images_train"] / raw_image.name
    train_label = layout["labels_train"] / raw_label.name
    val_image = layout["images_val"] / raw_image.name
    val_label = layout["labels_val"] / raw_label.name

    split_has_pairs = bool(
        collect_pairs(layout["images_train"], layout["labels_train"])
        or collect_pairs(layout["images_val"], layout["labels_val"])
    )
    copied = False
    for image_path, label_path in ((train_image, train_label), (val_image, val_label)):
        if image_path.exists() or label_path.exists():
            shutil.copy2(raw_image, image_path)
            shutil.copy2(raw_label, label_path)
            copied = True
    if copied:
        return
    # New samples join train by default (same as legacy).
    shutil.copy2(raw_image, train_image)
    shutil.copy2(raw_label, train_label)


def write_train_val_pairs(
    pairs: List[Tuple[Path, Path]],
    layout: Dict[str, Path],
    train_ratio: float,
    seed: int,
    duplicate_single_to_val: bool = False,
) -> Tuple[int, int]:
    if not pairs:
        raise BadRequest("当前没有可用于划分 train/val 的图片与标签配对数据。")
    for key in ("images_train", "labels_train", "images_val", "labels_val"):
        clear_directory(layout[key])
    ordered = list(pairs)
    random.Random(seed).shuffle(ordered)
    if len(ordered) == 1:
        train_pairs = [ordered[0]]
        val_pairs = [ordered[0]] if duplicate_single_to_val else []
    else:
        tentative = int(len(ordered) * train_ratio)
        train_count = min(max(tentative, 1), len(ordered) - 1)
        train_pairs, val_pairs = ordered[:train_count], ordered[train_count:]
    for image_path, label_path in train_pairs:
        shutil.copy2(image_path, layout["images_train"] / image_path.name)
        shutil.copy2(label_path, layout["labels_train"] / label_path.name)
    for image_path, label_path in val_pairs:
        shutil.copy2(image_path, layout["images_val"] / image_path.name)
        shutil.copy2(label_path, layout["labels_val"] / label_path.name)
    return len(train_pairs), len(val_pairs)


def seed_raw_if_needed(layout: Dict[str, Path]) -> List[Tuple[Path, Path]]:
    raw = collect_pairs(layout["images_raw"], layout["labels_raw"])
    if raw:
        return raw
    for image_key, label_key in (("images_train", "labels_train"), ("images_val", "labels_val")):
        pairs = collect_pairs(layout[image_key], layout[label_key])
        if pairs:
            for image_path, label_path in pairs:
                shutil.copy2(image_path, layout["images_raw"] / image_path.name)
                shutil.copy2(label_path, layout["labels_raw"] / label_path.name)
            return collect_pairs(layout["images_raw"], layout["labels_raw"])
    return []


def rewrite_labels_after_class_delete(layout: Dict[str, Path], deleted_index: int) -> None:
    for key in ("labels_raw", "labels_train", "labels_val"):
        labels_dir = layout[key]
        if not labels_dir.exists():
            continue
        for label_path in sorted(labels_dir.glob("*.txt")):
            updated: List[str] = []
            for line in label_path.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if not stripped:
                    continue
                parts = stripped.split()
                if len(parts) < 5:
                    updated.append(stripped)
                    continue
                try:
                    class_index = int(parts[0])
                except ValueError:
                    updated.append(stripped)
                    continue
                if class_index == deleted_index:
                    continue
                if class_index > deleted_index:
                    parts[0] = str(class_index - 1)
                updated.append(" ".join(parts))
            label_path.write_text("\n".join(updated), encoding="utf-8")


def copy_directory_contents(source_dir: Path, target_dir: Path) -> None:
    if not source_dir.exists() or not source_dir.is_dir():
        return
    target_dir.mkdir(parents=True, exist_ok=True)
    for child in source_dir.iterdir():
        target = target_dir / child.name
        if child.is_dir():
            shutil.copytree(child, target, dirs_exist_ok=True)
        else:
            shutil.copy2(child, target)


def read_classes_from_source_root(source_root: Path) -> List[str]:
    candidates = [source_root / "classes.txt", source_root / "dataset" / "classes.txt"]
    for candidate in candidates:
        if candidate.exists():
            classes = [line.strip() for line in candidate.read_text(encoding="utf-8").splitlines() if line.strip()]
            if classes:
                return classes
    raise RuntimeError("导入的数据集缺少 classes.txt。")


def resolve_source_root(extract_root: Path) -> Path:
    candidates = [extract_root / "classes.txt", extract_root / "dataset" / "classes.txt"]
    if any(path.exists() for path in candidates):
        return extract_root
    children = [path for path in extract_root.iterdir() if path.is_dir()]
    if len(children) == 1:
        return children[0]
    return extract_root
