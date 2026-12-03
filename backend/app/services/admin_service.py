from __future__ import annotations

import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.errors import BadRequest, NotFound
from ..core.time import to_iso
from ..db.models import Dataset, User
from ..db.repositories.models import ModelAssetRepository
from ..db.repositories.users import UserRepository
from ..schemas.admin import (
    AdminConsoleData,
    AdminConsoleResponse,
    ManagedAugmentationItem,
    ManagedDatasetItem,
)
from . import dataset_service, model_registry_service
from .storage import dataset_store, script_store, zip_utils
from .user_service import build_profile


def _build_managed_dataset(db: Session, dataset: Dataset, user: User) -> ManagedDatasetItem:
    owner = UserRepository(db).get(dataset.owner_id)
    return ManagedDatasetItem(
        name=dataset.name,
        uploaded_at=to_iso(dataset.created_at),
        is_public=dataset.visibility == "public",
        is_official=bool(owner and owner.role == "admin"),
        can_manage=dataset_service.can_write(user, dataset, owner),
        owner_username=owner.username if owner else None,
        owner_display_name=owner.display_name if owner else None,
    )


def _managed_augmentation_items() -> List[ManagedAugmentationItem]:
    active = script_store.active_script_path()
    items: List[ManagedAugmentationItem] = []
    for script_path in script_store.list_managed_paths():
        metadata = script_store.read_metadata(script_path)
        items.append(
            ManagedAugmentationItem(
                name=script_path.name,
                size_bytes=int(script_path.stat().st_size),
                uploaded_at=script_store.format_timestamp(script_path),
                is_active=active.resolve() == script_path.resolve(),
                is_builtin=False,
                display_name=str(metadata.get("display_name") or script_path.stem),
                version=str(metadata.get("version") or "") or None,
                description=str(metadata.get("description") or "") or None,
                dataset_types=[
                    str(item)
                    for item in metadata.get("dataset_types", [])
                    if str(item).strip()
                ],
                author=str(metadata.get("author") or "") or None,
            )
        )
    return items


def _builtin_augmentation_item() -> ManagedAugmentationItem:
    script_path = script_store.builtin_script_path()
    metadata = script_store.read_metadata(script_path)
    if not metadata.get("description"):
        metadata["description"] = "默认基础增强链路，适合快速完成通用叶片检测数据集的扩增与划分。"
    if not metadata.get("dataset_types"):
        metadata["dataset_types"] = ["通用", "叶片病害", "目标检测"]
    if not metadata.get("display_name"):
        metadata["display_name"] = "内置基础增强"
    return ManagedAugmentationItem(
        name=script_path.name,
        size_bytes=int(script_path.stat().st_size) if script_path.exists() else 0,
        uploaded_at=script_store.format_timestamp(script_path),
        is_active=script_store.active_script_path().resolve() == script_path.resolve(),
        is_builtin=True,
        display_name=str(metadata.get("display_name") or "内置基础增强"),
        version=str(metadata.get("version") or "builtin") or "builtin",
        description=str(metadata.get("description") or ""),
        dataset_types=[
            str(item)
            for item in metadata.get("dataset_types", [])
            if str(item).strip()
        ],
        author=str(metadata.get("author") or "系统内置"),
    )


def build_console(
    db: Session, user: User, message: str = "管理员总览已就绪。"
) -> AdminConsoleResponse:
    current_asset = model_registry_service.global_current_model(db)
    assets = ModelAssetRepository(db).list_all()
    datasets = list(db.scalars(select(Dataset).order_by(Dataset.created_at)))
    builtin_path = script_store.builtin_script_path()
    active_path = script_store.active_script_path()

    data = AdminConsoleData(
        current_user=build_profile(db, user),
        current_model=current_asset.name if current_asset else None,
        available_models=[asset.name for asset in assets],
        managed_models=model_registry_service.build_managed_models(db),
        managed_datasets=[_build_managed_dataset(db, item, user) for item in datasets],
        builtin_augmentation_script=builtin_path.name,
        active_augmentation_script=active_path.name if active_path else None,
        builtin_augmentation_item=_builtin_augmentation_item(),
        managed_augmentation_scripts=_managed_augmentation_items(),
    )
    return AdminConsoleResponse(message=message, data=data)


def admin_upload_model(
    db: Session,
    user: User,
    *,
    model_bytes: bytes,
    model_filename: str,
    labels_bytes: Optional[bytes] = None,
    metadata_bytes: Optional[bytes] = None,
    activate: bool = False,
    is_public: bool = True,
    display_name: Optional[str] = None,
) -> AdminConsoleResponse:
    asset = model_registry_service.upload_model(
        db,
        user,
        model_bytes=model_bytes,
        model_filename=model_filename,
        labels_bytes=labels_bytes,
        metadata_bytes=metadata_bytes,
        activate=activate,
        is_public=is_public,
        display_name=display_name,
    )
    visibility = "公开" if asset.visibility == "public" else "私有"
    message = f"已上传模型 {asset.display_name}（{visibility}）"
    if activate:
        message += "，并已设为当前模型。"
    return build_console(db, user, message=message)


def admin_upload_dataset(
    db: Session,
    user: User,
    *,
    archive_bytes: bytes,
    archive_filename: str,
    dataset_name: Optional[str] = None,
    is_public: bool = True,
):
    filename = Path(archive_filename or "").name
    if not filename.lower().endswith(".zip"):
        raise BadRequest("数据集压缩包必须是 .zip 格式。")
    if not archive_bytes:
        raise BadRequest("上传的数据集压缩包为空。")

    desired_name = dataset_name or Path(filename).stem
    with tempfile.TemporaryDirectory(prefix="dataset_import_") as temp_dir_name:
        temp_dir = Path(temp_dir_name)
        archive_path = temp_dir / "dataset.zip"
        archive_path.write_bytes(archive_bytes)
        extract_root = temp_dir / "extract"
        zip_utils.safe_extract_zip(archive_path, extract_root)
        source_root = dataset_store.resolve_source_root(extract_root)
        key = dataset_service.import_source_root(db, desired_name, source_root, user, is_public)

    visibility = "公开" if is_public else "私有"
    return dataset_service.build_classes_response(
        db, user, key, message=f"已导入{visibility}数据集：{key}"
    )


def admin_upload_augmentation_script(
    db: Session,
    user: User,
    *,
    script_bytes: bytes,
    script_filename: str,
    activate: bool = True,
    display_name: Optional[str] = None,
    version: Optional[str] = None,
    dataset_types: Optional[str] = None,
    description: Optional[str] = None,
    author: Optional[str] = None,
) -> AdminConsoleResponse:
    filename = Path(script_filename or "").name
    if not filename.lower().endswith(".py"):
        raise BadRequest("增强算法文件必须是 .py 脚本。")
    if not script_bytes:
        raise BadRequest("上传的增强算法脚本为空。")

    target = script_store.unique_target(Path(filename).stem or "augmentation_algorithm")
    target.write_bytes(script_bytes)
    dataset_type_list = [
        item.strip() for item in str(dataset_types or "").replace(",", "|").split("|") if item.strip()
    ]
    script_store.write_metadata(
        target,
        {
            "display_name": display_name,
            "version": version,
            "dataset_types": dataset_type_list,
            "description": description,
            "author": author or user.display_name or user.username,
        },
    )
    if activate:
        script_store.write_active_override(target.name)

    message = f"已上传增强算法 {target.name}"
    message += "，并设为当前生效脚本。" if activate else "。"
    return build_console(db, user, message=message)


def admin_select_augmentation_script(
    db: Session, user: User, script_name: Optional[str]
) -> AdminConsoleResponse:
    normalized = Path(script_name or "").name
    if not normalized:
        script_store.clear_active_override()
        return build_console(db, user, message="已切回内置增强算法。")

    script_path = script_store.algorithms_dir() / normalized
    if not script_path.exists() or script_path.suffix.lower() != ".py":
        raise NotFound(f"增强算法脚本不存在：{normalized}")
    script_store.write_active_override(normalized)
    return build_console(db, user, message=f"已切换当前增强算法：{normalized}")


def admin_delete_augmentation_script(
    db: Session, user: User, script_name: str
) -> AdminConsoleResponse:
    normalized = Path(script_name or "").name
    if not normalized or not normalized.lower().endswith(".py"):
        raise BadRequest("增强算法脚本名无效。")

    script_path = script_store.algorithms_dir() / normalized
    if not script_path.exists() or not script_path.is_file():
        raise NotFound(f"增强算法脚本不存在：{normalized}")

    was_active = (script_store.read_active_override() or "") == normalized
    try:
        script_path.unlink()
        script_store.metadata_path(script_path).unlink(missing_ok=True)
    except OSError as exc:
        raise BadRequest(f"删除增强算法失败：{normalized}") from exc

    if was_active:
        script_store.clear_active_override()
        message = f"已删除增强算法 {normalized}，并切回内置增强算法。"
    else:
        message = f"已删除增强算法 {normalized}。"
    return build_console(db, user, message=message)
