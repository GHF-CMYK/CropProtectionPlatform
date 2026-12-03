from __future__ import annotations

import shutil
import threading
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.errors import BadRequest, NotFound
from ..core.ids import ulid
from ..db.models import Dataset, User
from ..db.repositories.users import UserRepository
from ..schemas.datasets import (
    AnnotationClassesData,
    AnnotationClassesResponse,
    AnnotationDatasetItem,
)
from .knowledge_base_service import build_knowledge_service
from .storage import dataset_store

_ADVICE_TASKS: set[Tuple[str, str]] = set()
_ADVICE_LOCK = threading.Lock()


def default_dataset_name(user: User) -> str:
    settings = get_settings()
    if user.role == "admin":
        return dataset_store.safe_dataset_name(settings.default_annotation_dataset_name)
    return dataset_store.safe_dataset_name(
        f"{user.username}_{settings.default_annotation_dataset_name}"
    )


def sync_datasets(db: Session) -> None:
    root = dataset_store.dataset_root()
    rows = {row.name: row for row in db.scalars(select(Dataset))}
    admin = UserRepository(db).primary_admin()
    changed = False
    for path in root.iterdir():
        if not path.is_dir():
            continue
        existing = rows.get(path.name)
        if existing is not None:
            if not existing.storage_dir:
                existing.storage_dir = path.name
                changed = True
            continue
        if admin is None:
            continue
        row = Dataset(
            id=ulid(),
            name=path.name,
            display_name=path.name,
            owner_id=admin.id,
            visibility="private",
            storage_dir=path.name,
        )
        db.add(row)
        rows[path.name] = row
        changed = True
    if changed:
        db.commit()


def get_dataset(db: Session, name: str) -> Optional[Dataset]:
    return db.scalar(select(Dataset).where(Dataset.name == name))


def _owner(db: Session, dataset: Optional[Dataset]) -> Optional[User]:
    if dataset is None:
        return None
    return UserRepository(db).get(dataset.owner_id)


def can_read(user: User, dataset: Optional[Dataset], owner: Optional[User]) -> bool:
    if user.role == "admin":
        return True
    if dataset is None:
        return False
    if dataset.owner_id == user.id:
        return True
    return dataset.visibility == "public"


def can_write(user: User, dataset: Optional[Dataset], owner: Optional[User]) -> bool:
    # Legacy behaviour: public datasets are writable by any authenticated user.
    return (
        user.role == "admin"
        or (dataset is not None and dataset.owner_id == user.id)
        or (dataset is not None and dataset.visibility == "public")
    )


def layout_for(dataset: Dataset) -> Dict[str, Path]:
    return dataset_store.structure(dataset.storage_dir or dataset.name)


def build_dataset_item(db: Session, dataset: Dataset, user: User) -> AnnotationDatasetItem:
    owner = _owner(db, dataset)
    layout = layout_for(dataset)
    image_count = (
        dataset_store.count_raw_images(layout) if layout["images_raw"].exists() else 0
    )
    return AnnotationDatasetItem(
        name=dataset.name,
        is_public=dataset.visibility == "public",
        is_official=bool(owner and owner.role == "admin"),
        can_write=can_write(user, dataset, owner),
        image_count=image_count,
        owner_username=owner.username if owner else None,
        owner_display_name=owner.display_name if owner else None,
    )


def list_datasets(db: Session, user: User) -> List[str]:
    sync_datasets(db)
    root = dataset_store.dataset_root()
    directory_names = {path.name for path in root.iterdir() if path.is_dir()}
    rows = {row.name: row for row in db.scalars(select(Dataset))}

    if user.role == "admin":
        return sorted(directory_names | set(rows))

    accessible: set[str] = set()
    for name, row in rows.items():
        if can_read(user, row, _owner(db, row)):
            accessible.add(name)
    for name in directory_names:
        row = rows.get(name)
        if row is not None and can_read(user, row, _owner(db, row)):
            accessible.add(name)
    return sorted(accessible)


def ensure_access(
    db: Session,
    dataset_name: Optional[str],
    user: User,
    *,
    allow_auto_create: bool = False,
) -> str:
    requested = dataset_name or default_dataset_name(user)
    key = dataset_store.safe_dataset_name(requested)
    sync_datasets(db)
    dataset = get_dataset(db, key)
    if dataset is not None:
        if can_read(user, dataset, _owner(db, dataset)):
            return key
        raise NotFound(f"数据集不存在：{key}")

    directory = dataset_store.structure(key)["dataset_dir"]
    if user.role == "admin" and directory.exists():
        db.add(
            Dataset(
                id=ulid(),
                name=key,
                display_name=key,
                owner_id=user.id,
                visibility="private",
                storage_dir=key,
            )
        )
        db.commit()
        return key
    if allow_auto_create:
        return create_dataset(db, key, user)
    raise NotFound(f"数据集不存在：{key}")


def ensure_write_access(
    db: Session,
    dataset_name: Optional[str],
    user: User,
    *,
    allow_auto_create: bool = False,
) -> str:
    requested = dataset_name or default_dataset_name(user)
    key = dataset_store.safe_dataset_name(requested)
    sync_datasets(db)
    dataset = get_dataset(db, key)
    if dataset is not None:
        if can_write(user, dataset, _owner(db, dataset)):
            return key
        raise BadRequest(
            f"当前数据集不可写：{key}。请切换到你自己的数据集，或先新建一个可写数据集。"
        )

    directory = dataset_store.structure(key)["dataset_dir"]
    if user.role == "admin" and directory.exists():
        db.add(
            Dataset(
                id=ulid(),
                name=key,
                display_name=key,
                owner_id=user.id,
                visibility="private",
                storage_dir=key,
            )
        )
        db.commit()
        return key
    if allow_auto_create:
        return create_dataset(db, key, user)
    raise NotFound(f"数据集不存在：{key}")


def create_dataset(
    db: Session,
    dataset_name: str,
    user: User,
    source_dataset: Optional[str] = None,
    is_public: bool = False,
    class_template_key: Optional[str] = None,
) -> str:
    key = dataset_store.safe_dataset_name(dataset_name)
    directory = dataset_store.structure(key)["dataset_dir"]
    existing = get_dataset(db, key)

    if existing is not None:
        if existing.owner_id == user.id:
            existing.visibility = "public" if is_public else existing.visibility
            db.commit()
            return key
        if user.role == "admin":
            existing.visibility = "public" if is_public else existing.visibility
            db.commit()
            return key
        raise BadRequest("当前数据集名称不可用，请更换一个新名称。")

    if directory.exists():
        if user.role == "admin":
            db.add(
                Dataset(
                    id=ulid(),
                    name=key,
                    display_name=key,
                    owner_id=user.id,
                    visibility="public" if is_public else "private",
                    storage_dir=key,
                )
            )
            db.commit()
            return key
        raise BadRequest("当前数据集名称不可用，请更换一个新名称。")

    if source_dataset:
        source_classes = load_classes(db, source_dataset, user)[1]
    elif class_template_key:
        template = dataset_store.get_class_template(class_template_key)
        if not template:
            raise BadRequest(f"未知的数据集类别模板：{class_template_key}")
        source_classes = list(template["classes"])
    else:
        source_classes = dataset_store.load_base_classes()

    dataset_store.ensure_structure(key, source_classes)
    db.add(
        Dataset(
            id=ulid(),
            name=key,
            display_name=key,
            owner_id=user.id,
            visibility="public" if is_public else "private",
            storage_dir=key,
        )
    )
    db.commit()
    return key


def delete_dataset(db: Session, dataset_name: str, user: User) -> str:
    key = dataset_store.safe_dataset_name(dataset_name)
    sync_datasets(db)
    dataset = get_dataset(db, key)
    layout = dataset_store.structure(key)

    if dataset is not None:
        if not can_write(user, dataset, _owner(db, dataset)):
            raise NotFound(f"数据集不存在：{key}")
    elif user.role == "admin" and layout["dataset_dir"].exists():
        dataset = Dataset(
            id=ulid(),
            name=key,
            display_name=key,
            owner_id=user.id,
            visibility="private",
            storage_dir=key,
        )
        db.add(dataset)
    else:
        raise NotFound(f"数据集不存在：{key}")

    if layout["dataset_dir"].is_dir():
        shutil.rmtree(layout["dataset_dir"])
    elif layout["dataset_dir"].exists():
        layout["dataset_dir"].unlink()

    build_knowledge_service(db).delete_dataset_entries(key)
    if get_dataset(db, key) is not None:
        db.delete(dataset)
    db.commit()

    remaining = list_datasets(db, user)
    return remaining[0] if remaining else ""


def load_classes(
    db: Session,
    dataset_name: Optional[str],
    user: User,
    *,
    require_write: bool = False,
    allow_auto_create: bool = True,
) -> Tuple[str, List[str], Dict[str, Path]]:
    if require_write:
        key = ensure_write_access(db, dataset_name, user, allow_auto_create=allow_auto_create)
    else:
        key = ensure_access(db, dataset_name, user, allow_auto_create=allow_auto_create)

    layout = dataset_store.structure(key)
    classes = dataset_store.read_classes_file(key)
    if classes:
        if require_write:
            dataset_store.ensure_structure(key, classes)
        return key, classes, layout

    base_classes = dataset_store.load_base_classes()
    if require_write:
        dataset_store.ensure_structure(key, base_classes)
    return key, base_classes, layout


def build_classes_response(
    db: Session,
    user: User,
    dataset_name: Optional[str] = None,
    message: str = "annotation classes available",
) -> AnnotationClassesResponse:
    templates = dataset_store.build_class_templates()
    available_datasets = list_datasets(db, user)
    available_items = [
        build_dataset_item(db, get_dataset(db, name), user)  # type: ignore[arg-type]
        for name in available_datasets
        if get_dataset(db, name) is not None
    ]
    requested = dataset_store.safe_dataset_name(dataset_name) if dataset_name else ""
    selected = requested or (available_datasets[0] if available_datasets else "")

    if not selected:
        return AnnotationClassesResponse(
            message=message,
            data=AnnotationClassesData(
                selected_dataset="",
                available_datasets=[],
                available_dataset_items=[],
                classes=[],
                class_templates=templates,
                class_advices=[],
                dataset_dir="",
                images_dir="",
                labels_dir="",
                source_pair_count=0,
                source_image_count=0,
                annotated_source_count=0,
                source_images=[],
                train_pair_count=0,
                val_pair_count=0,
                selected_dataset_template_key="blank",
                selected_dataset_is_public=False,
                selected_dataset_is_official=False,
                selected_dataset_owner_username=None,
                selected_dataset_owner_display_name=None,
                selected_dataset_can_write=False,
            ),
        )

    selected, classes, layout = load_classes(db, selected, user, allow_auto_create=False)
    if selected not in available_datasets:
        available_datasets = sorted(set(available_datasets + [selected]))
        available_items = [
            build_dataset_item(db, get_dataset(db, name), user)  # type: ignore[arg-type]
            for name in available_datasets
            if get_dataset(db, name) is not None
        ]

    dataset = get_dataset(db, selected)
    item = next((entry for entry in available_items if entry.name == selected), None)
    if item is None and dataset is not None:
        item = build_dataset_item(db, dataset, user)

    source_pair_count = dataset_store.count_available_pairs(layout)
    source_image_count = dataset_store.count_raw_images(layout)
    annotated_source_count = dataset_store.count_annotated_images(layout)
    source_images = dataset_store.build_source_image_items(layout)
    train_pair_count = len(dataset_store.collect_pairs(layout["images_train"], layout["labels_train"]))
    val_pair_count = len(dataset_store.collect_pairs(layout["images_val"], layout["labels_val"]))
    class_advices = build_knowledge_service(db).build_dataset_class_advices(
        selected, classes, current_user={"id": user.id}
    )

    return AnnotationClassesResponse(
        message=message,
        data=AnnotationClassesData(
            selected_dataset=selected,
            available_datasets=available_datasets,
            available_dataset_items=available_items,
            classes=classes,
            class_templates=templates,
            class_advices=class_advices,
            dataset_dir=str(layout["dataset_dir"]),
            images_dir=str(layout["images_raw"]),
            labels_dir=str(layout["labels_raw"]),
            source_pair_count=source_pair_count,
            source_image_count=source_image_count,
            annotated_source_count=annotated_source_count,
            source_images=source_images,
            train_pair_count=train_pair_count,
            val_pair_count=val_pair_count,
            selected_dataset_template_key=dataset_store.detect_template_key(classes, templates),
            selected_dataset_is_public=bool(item and item.is_public),
            selected_dataset_is_official=bool(item and item.is_official),
            selected_dataset_owner_username=item.owner_username if item else None,
            selected_dataset_owner_display_name=item.owner_display_name if item else None,
            selected_dataset_can_write=bool(item and item.can_write),
        ),
    )


def import_source_root(
    db: Session,
    dataset_name: str,
    source_root: Path,
    user: User,
    is_public: bool,
) -> str:
    key = dataset_store.safe_dataset_name(dataset_name)
    layout = dataset_store.structure(key)
    if get_dataset(db, key) is not None or layout["dataset_dir"].exists():
        raise BadRequest("当前数据集名称不可用，请更换一个新名称。")

    classes = dataset_store.read_classes_from_source_root(source_root)
    try:
        _, target = dataset_store.ensure_structure(key, classes)
        for relative in (
            Path("images/raw"),
            Path("labels/raw"),
            Path("images/train"),
            Path("labels/train"),
            Path("images/val"),
            Path("labels/val"),
        ):
            dataset_store.copy_directory_contents(source_root / relative, target["dataset_dir"] / relative)

        images_root = source_root / "images"
        labels_root = source_root / "labels"
        if images_root.exists() and labels_root.exists():
            nested = any(
                (images_root / part).exists() or (labels_root / part).exists()
                for part in ("raw", "train", "val")
            )
            if not nested:
                dataset_store.copy_directory_contents(images_root, target["images_raw"])
                dataset_store.copy_directory_contents(labels_root, target["labels_raw"])

        if (
            dataset_store.count_available_pairs(target) <= 0
            and not dataset_store.collect_pairs(target["images_train"], target["labels_train"])
            and not dataset_store.collect_pairs(target["images_val"], target["labels_val"])
        ):
            raise BadRequest("导入后的数据集没有找到任何可用的图片标签对。")

        db.add(
            Dataset(
                id=ulid(),
                name=key,
                display_name=key,
                owner_id=user.id,
                visibility="public" if is_public else "private",
                storage_dir=key,
            )
        )
        db.commit()
        return key
    except Exception:
        shutil.rmtree(layout["dataset_dir"], ignore_errors=True)
        db.rollback()
        raise


def schedule_class_advice(dataset_key: str, class_name: str, user_id: int) -> None:
    task_key = (dataset_key, class_name)
    with _ADVICE_LOCK:
        if task_key in _ADVICE_TASKS:
            return
        _ADVICE_TASKS.add(task_key)

    def worker() -> None:
        from ..db.session import get_session_factory

        db = get_session_factory()()
        try:
            build_knowledge_service(db).ensure_annotation_class_advice(
                dataset_key, class_name, {"id": user_id}
            )
        except Exception:
            pass
        finally:
            db.close()
            with _ADVICE_LOCK:
                _ADVICE_TASKS.discard(task_key)

    threading.Thread(target=worker, name=f"class-advice-{dataset_key}", daemon=True).start()
