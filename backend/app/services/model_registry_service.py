from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.errors import BadRequest, Forbidden, NotFound
from ..core.ids import ulid
from ..core.time import to_iso
from ..db.models import ModelAsset, User
from ..db.repositories.models import (
    AppSettingRepository,
    ModelAssetRepository,
)
from ..db.repositories.users import UserRepository
from ..schemas.models import (
    ManagedModelItem,
    ModelAccessItem,
    ModelsData,
    TrainingBaseItem,
    TrainingBasesData,
)
from .runtime import clear_inference_cache, get_inference_service
from .storage import asset_paths, validation
from .storage.zip_utils import create_zip_archive

PLATFORM_DEFAULT_KEY = "platform_default_model_id"

TRAINING_BASE_MODELS = [
    {"name": "yolov8n.pt", "label": "YOLOv8 Nano（推荐，轻量级）", "description": "最小模型，速度快，适合普通硬件"},
    {"name": "yolov8s.pt", "label": "YOLOv8 Small", "description": "小型模型，速度与精度平衡"},
    {"name": "yolov8m.pt", "label": "YOLOv8 Medium", "description": "中型模型，精度较高"},
    {"name": "yolov8l.pt", "label": "YOLOv8 Large", "description": "大型模型，精度更高"},
    {"name": "yolov8x.pt", "label": "YOLOv8 XLarge", "description": "最大模型，精度最高，速度慢"},
]


def training_bases() -> TrainingBasesData:
    settings = get_settings()
    return TrainingBasesData(
        models=[TrainingBaseItem(**item) for item in TRAINING_BASE_MODELS],
        default_model=settings.training_base_model or "yolov8n.pt",
    )


def _require_visible(db: Session, user: User, model_name: str) -> ModelAsset:
    asset = ModelAssetRepository(db).get_by_name(model_name)
    if asset is None:
        raise NotFound(f"模型不存在：{model_name}")
    if user.role != "admin" and asset.owner_id != user.id and asset.visibility != "public":
        raise Forbidden("无权访问该模型。")
    return asset


def _can_manage(user: User, asset: ModelAsset) -> bool:
    return user.role == "admin" or asset.owner_id == user.id


def global_current_model(db: Session) -> Optional[ModelAsset]:
    model_id = AppSettingRepository(db).get(PLATFORM_DEFAULT_KEY)
    return ModelAssetRepository(db).get(model_id) if model_id else None


def resolve_current_model(db: Session, user: User) -> Optional[ModelAsset]:
    """Legacy `get_current_model_name_for_user`: global model if accessible."""
    assets = ModelAssetRepository(db).accessible_for(user)
    current = global_current_model(db)
    if current is None:
        return None
    return next((asset for asset in assets if asset.id == current.id), None)


def resolve_preferred_model(db: Session, user: User) -> Optional[ModelAsset]:
    """Legacy `get_preferred_model_name_for_user`: global, else first accessible."""
    assets = ModelAssetRepository(db).accessible_for(user)
    current = global_current_model(db)
    if current is not None:
        match = next((asset for asset in assets if asset.id == current.id), None)
        if match is not None:
            return match
    return assets[0] if assets else None


def resolve_for_user(db: Session, user: User, model_name: Optional[str]) -> ModelAsset:
    if model_name:
        return _require_visible(db, user, model_name)
    preferred = resolve_preferred_model(db, user)
    if preferred is None:
        raise NotFound("当前没有你可访问的模型，请联系管理员上传公开模型或使用你自己的模型。")
    return preferred


def build_models_data(db: Session, user: User) -> ModelsData:
    repo = ModelAssetRepository(db)
    assets = repo.accessible_for(user)
    current = resolve_current_model(db, user)
    preferred = resolve_preferred_model(db, user)
    users = {item.id: item for item in UserRepository(db).list_all()}

    items: List[ModelAccessItem] = []
    for asset in assets:
        owner = users.get(asset.owner_id)
        items.append(
            ModelAccessItem(
                name=asset.name,
                display_name=asset.display_name or asset.name,
                is_active=bool(preferred and preferred.id == asset.id),
                is_public=asset.visibility == "public",
                is_official=bool(owner and owner.role == "admin"),
                can_manage=_can_manage(user, asset),
                owner_username=owner.username if owner else None,
                owner_display_name=owner.display_name if owner else None,
            )
        )

    return ModelsData(
        current_model=current.name if current else None,
        available_models=[asset.name for asset in assets],
        available_model_items=items,
    )


def build_managed_models(db: Session) -> List[ManagedModelItem]:
    repo = ModelAssetRepository(db)
    users = {item.id: item for item in UserRepository(db).list_all()}
    current = AppSettingRepository(db).get(PLATFORM_DEFAULT_KEY)
    items: List[ManagedModelItem] = []
    for asset in repo.list_all():
        owner = users.get(asset.owner_id)
        labels = asset_paths.labels_path(asset)
        meta = asset_paths.meta_path(asset)
        items.append(
            ManagedModelItem(
                name=asset.name,
                display_name=asset.display_name or asset.name,
                size_bytes=asset.size_bytes,
                uploaded_at=to_iso(asset.created_at),
                has_labels=bool(labels and labels.exists()),
                has_metadata=bool(meta and meta.exists()),
                is_active=(asset.id == current),
                is_public=asset.visibility == "public",
                is_official=bool(owner and owner.role == "admin"),
                can_manage=True,
                owner_username=owner.username if owner else None,
                owner_display_name=owner.display_name if owner else None,
            )
        )
    return items


def _unique_model_name(db: Session, stem: str) -> str:
    repo = ModelAssetRepository(db)
    candidate = f"{stem}.onnx"
    index = 1
    while repo.get_by_name(candidate) is not None:
        index += 1
        candidate = f"{stem}-{index}.onnx"
    return candidate


def upload_model(
    db: Session,
    user: User,
    *,
    model_bytes: bytes,
    model_filename: str,
    labels_bytes: Optional[bytes] = None,
    metadata_bytes: Optional[bytes] = None,
    activate: bool = False,
    is_public: bool = False,
    display_name: Optional[str] = None,
) -> ModelAsset:
    settings = get_settings()
    validation.ensure_upload_size(model_bytes)
    if not str(model_filename or "").lower().endswith(".onnx"):
        raise BadRequest("模型文件必须是 .onnx 格式。")

    stem = Path(model_filename).stem.strip() or "model"
    logical_name = _unique_model_name(db, stem)
    final_stem = Path(logical_name).stem
    directory = asset_paths.new_asset_dir(settings.models_dir)
    onnx_path = directory / f"{final_stem}.onnx"

    try:
        validation.write_bytes(onnx_path, model_bytes)
        validation.validate_onnx_file(onnx_path)

        labels_name = f"{final_stem}.labels.json"
        meta_name = f"{final_stem}.meta.json"
        if labels_bytes is not None:
            labels = validation.validate_labels_bytes(labels_bytes)
            (directory / labels_name).write_text(
                json.dumps(labels, ensure_ascii=False), encoding="utf-8"
            )
        if metadata_bytes is not None:
            metadata = validation.validate_metadata_bytes(metadata_bytes)
            (directory / meta_name).write_text(
                json.dumps(metadata, ensure_ascii=False), encoding="utf-8"
            )
    except Exception:
        shutil.rmtree(directory, ignore_errors=True)
        raise

    asset = ModelAsset(
        id=ulid(),
        name=logical_name,
        display_name=(display_name or stem)[:255],
        owner_id=user.id,
        visibility="public" if is_public else "private",
        source="upload",
        storage_dir=str(directory),
        onnx_filename=onnx_path.name,
        labels_filename=labels_name,
        meta_filename=meta_name,
        size_bytes=len(model_bytes),
        checksum_sha256=validation.sha256_bytes(model_bytes),
    )
    ModelAssetRepository(db).add(asset)
    db.flush()

    if activate or global_current_model(db) is None:
        AppSettingRepository(db).set(PLATFORM_DEFAULT_KEY, asset.id)
    db.commit()
    return asset


def select_model(db: Session, user: User, model_name: str) -> ModelAsset:
    asset = _require_visible(db, user, model_name)
    try:
        get_inference_service().ensure_model_ready(asset.name)
    except RuntimeError as exc:
        raise BadRequest(str(exc)) from exc

    # Legacy behaviour: selecting a model switches it for the whole deployment.
    AppSettingRepository(db).set(PLATFORM_DEFAULT_KEY, asset.id)
    return asset


def delete_model(db: Session, user: User, model_name: str) -> ModelAsset:
    asset = _require_visible(db, user, model_name)
    if not _can_manage(user, asset):
        raise Forbidden("无权删除该模型。")

    settings = get_settings()
    if AppSettingRepository(db).get(PLATFORM_DEFAULT_KEY) == asset.id:
        AppSettingRepository(db).set(PLATFORM_DEFAULT_KEY, None)

    name = asset.name
    ModelAssetRepository(db).delete(asset)
    db.commit()

    asset_paths.remove_asset_dir(asset, settings.models_dir)
    clear_inference_cache(name)
    return asset


def download_model(db: Session, user: User, model_name: str) -> Tuple[Path, str]:
    asset = _require_visible(db, user, model_name)
    onnx = asset_paths.onnx_path(asset)
    if onnx is None or not onnx.exists():
        raise NotFound(f"模型文件不存在：{model_name}")

    stem = Path(asset.name).stem
    members = [(onnx, Path(stem) / onnx.name)]
    for candidate in (asset_paths.labels_path(asset), asset_paths.meta_path(asset)):
        if candidate and candidate.exists():
            members.append((candidate, Path(stem) / candidate.name))
    archive = create_zip_archive(members, prefix="model_download_")
    return archive, f"{stem}_model.zip"


def health_payload(db: Session, user: Optional[User]) -> dict:
    service = get_inference_service()

    if user is None:
        asset = global_current_model(db)
        available = [item.name for item in ModelAssetRepository(db).list_all()]
        current_name = asset.name if asset else None
        loaded = bool(asset and current_name in service.sessions)
        error = service.load_error if asset else None
        if asset is None:
            error = service.load_error or f"当前没有可用的 ONNX 模型：{get_settings().models_dir}"
    else:
        available_assets = ModelAssetRepository(db).accessible_for(user)
        available = [item.name for item in available_assets]
        asset = resolve_current_model(db, user)
        current_name = asset.name if asset else None
        if asset is None:
            error = (
                "当前没有你可访问的模型，请联系管理员上传公开模型或使用你自己的模型。"
                if not available
                else None
            )
            loaded = False
        else:
            loaded = current_name in service.sessions
            error = service.model_errors.get(current_name) or service.load_error

    return {
        "status": "正常",
        "model_loaded": loaded,
        "model_error": error,
        "current_model": current_name,
        "available_models": available,
    }
