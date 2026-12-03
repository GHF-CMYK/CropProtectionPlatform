from __future__ import annotations

import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Tuple

from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.errors import AppError, BadRequest
from ..db.models import User
from ..schemas.datasets import AnnotationAugmentData
from . import dataset_service
from .storage import dataset_store, script_store


def active_script_path() -> Path:
    return script_store.active_script_path()


def _run_script(dataset_key: str, layout, copies: int, seed: int) -> Tuple[List[Tuple[Path, Path]], int, Path]:
    raw_pairs = dataset_store.seed_raw_if_needed(layout)
    if not raw_pairs:
        raise BadRequest(f"数据集“{dataset_key}”没有可用于增强的原始图片。")

    script_path = active_script_path()
    if not script_path.exists():
        raise AppError(f"增强脚本不存在：{script_path}", status_code=500)

    temp_root = Path(
        tempfile.mkdtemp(prefix=f"augment_{dataset_key}_", dir=str(layout["dataset_dir"]))
    )
    temp_images = temp_root / "images"
    temp_labels = temp_root / "labels"
    temp_images.mkdir(parents=True, exist_ok=True)
    temp_labels.mkdir(parents=True, exist_ok=True)

    command = [
        sys.executable,
        str(script_path),
        "--images", str(layout["images_raw"]),
        "--labels", str(layout["labels_raw"]),
        "--out-images", str(temp_images),
        "--out-labels", str(temp_labels),
        "--copies", str(max(1, copies)),
        "--seed", str(seed),
    ]
    env = os.environ.copy()
    env.setdefault("PYTHONIOENCODING", "utf-8")
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    if result.returncode != 0:
        shutil.rmtree(temp_root, ignore_errors=True)
        detail = (result.stderr or result.stdout or "增强脚本执行失败。").strip()
        raise AppError(detail, status_code=500)

    augmented = dataset_store.collect_pairs(temp_images, temp_labels)
    return augmented, len(raw_pairs), temp_root


def rebuild_train_val_split(
    db: Session,
    dataset_name: str,
    user: User,
    train_ratio: float,
    seed: int,
    copies: int,
) -> AnnotationAugmentData:
    key, classes, layout = dataset_service.load_classes(
        db, dataset_name, user, require_write=True
    )
    dataset_store.ensure_structure(key, classes)
    raw_pairs = dataset_store.seed_raw_if_needed(layout)
    if not raw_pairs:
        raise BadRequest(f"数据集“{key}”没有可用于划分的数据源图片。")

    augmented_pairs, source_count, temp_root = _run_script(key, layout, copies, seed)
    try:
        all_pairs = list(raw_pairs) + list(augmented_pairs)
        if not all_pairs:
            raise BadRequest(f"数据集“{key}”没有生成任何有效的图片与标签配对数据。")

        for dir_key in ("images_train", "labels_train", "images_val", "labels_val"):
            dataset_store.clear_directory(layout[dir_key])

        rng = random.Random(seed)
        rng.shuffle(all_pairs)
        if len(all_pairs) == 1:
            train_count = 1
        else:
            tentative = int(len(all_pairs) * train_ratio)
            train_count = min(max(tentative, 1), len(all_pairs) - 1)
        val_count = len(all_pairs) - train_count

        for index, (image_path, label_path) in enumerate(all_pairs):
            target_images = layout["images_train"] if index < train_count else layout["images_val"]
            target_labels = layout["labels_train"] if index < train_count else layout["labels_val"]
            shutil.copy2(image_path, target_images / image_path.name)
            shutil.copy2(label_path, target_labels / label_path.name)
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)

    dataset_store.ensure_structure(key, classes)
    return AnnotationAugmentData(
        dataset_name=key,
        source_count=source_count,
        augmented_count=len(augmented_pairs),
        total_count=len(all_pairs),
        train_count=train_count,
        val_count=val_count,
        raw_images_dir=str(layout["images_raw"]),
        train_images_dir=str(layout["images_train"]),
        val_images_dir=str(layout["images_val"]),
    )
