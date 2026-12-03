from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from starlette.background import BackgroundTask

from ...core.config import get_settings
from ...core.errors import BadRequest
from ...db.models import User
from ...db.session import get_db
from ...schemas.models import (
    ModelDeleteRequest,
    ModelTrainRequest,
    ModelTrainResponse,
    ModelTrainTaskResponse,
    ModelsResponse,
    TrainingBasesResponse,
)
from ...services import model_registry_service, training_service
from ..deps import get_current_user

router = APIRouter(tags=["models"])


@router.get("/models/training-bases", response_model=TrainingBasesResponse)
def training_bases(_user: User = Depends(get_current_user)) -> TrainingBasesResponse:
    return TrainingBasesResponse(data=model_registry_service.training_bases())


def _resolve_train_params(payload: ModelTrainRequest):
    settings = get_settings()
    dataset_name = str(payload.dataset_name or "").strip()
    base_model = (payload.base_model or settings.training_base_model).strip()
    model_name = (payload.model_name or "").strip() or None
    epochs = payload.epochs if payload.epochs is not None else settings.training_epochs
    imgsz = payload.imgsz if payload.imgsz is not None else settings.training_imgsz
    train_ratio = (
        payload.train_ratio if payload.train_ratio is not None else settings.augment_train_ratio
    )
    if not dataset_name:
        raise BadRequest("训练时必须填写数据集名称。")
    if not base_model:
        raise BadRequest("训练时必须选择基础模型。")
    if epochs < 1:
        raise BadRequest("训练轮数至少要为 1。")
    if imgsz < 32:
        raise BadRequest("训练图片尺寸至少要为 32。")
    if not 0.1 <= train_ratio <= 0.95:
        raise BadRequest("训练集比例必须在 0.1 到 0.95 之间。")
    return dataset_name, base_model, model_name, epochs, imgsz, train_ratio


@router.post("/models/train", response_model=ModelTrainResponse)
def train_model(
    payload: ModelTrainRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ModelTrainResponse:
    params = _resolve_train_params(payload)
    data = training_service.sync_train(db, user, payload)
    return ModelTrainResponse(message="模型训练并导出成功。", data=data)


@router.post("/models/train/tasks", response_model=ModelTrainTaskResponse)
def start_train_model_task(
    payload: ModelTrainRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ModelTrainTaskResponse:
    dataset_name, base_model, model_name, epochs, imgsz, train_ratio = _resolve_train_params(payload)
    data = training_service.start_training_task(
        db, user, dataset_name, base_model, model_name, epochs, imgsz, train_ratio
    )
    return ModelTrainTaskResponse(message="模型训练任务已启动。", data=data)


@router.get("/models/train/tasks/{task_id}", response_model=ModelTrainTaskResponse)
def get_train_model_task(
    task_id: str,
    user: User = Depends(get_current_user),
) -> ModelTrainTaskResponse:
    return ModelTrainTaskResponse(
        message="模型训练任务状态。",
        data=training_service.get_train_task_data(task_id, user),
    )


@router.get("/models", response_model=ModelsResponse)
def list_models(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ModelsResponse:
    return ModelsResponse(
        message="模型列表已就绪。",
        data=model_registry_service.build_models_data(db, user),
    )


@router.post("/models/upload", response_model=ModelsResponse)
async def upload_model(
    model_file: UploadFile = File(...),
    labels_file: Optional[UploadFile] = File(default=None),
    metadata_file: Optional[UploadFile] = File(default=None),
    activate: bool = Form(default=False),
    is_public: bool = Form(default=False),
    display_name: Optional[str] = Form(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ModelsResponse:
    model_bytes = await model_file.read()
    labels_bytes = await labels_file.read() if labels_file is not None else None
    metadata_bytes = await metadata_file.read() if metadata_file is not None else None

    asset = model_registry_service.upload_model(
        db,
        user,
        model_bytes=model_bytes,
        model_filename=model_file.filename or "model.onnx",
        labels_bytes=labels_bytes,
        metadata_bytes=metadata_bytes,
        activate=activate,
        is_public=is_public,
        display_name=display_name,
    )
    owner_label = "官方" if user.role == "admin" else "用户"
    visibility = "公开" if asset.visibility == "public" else "私有"
    message = f"已上传{owner_label}模型 {asset.display_name}（{visibility}）"
    if activate:
        message += "，并已设为当前模型。"
    return ModelsResponse(message=message, data=model_registry_service.build_models_data(db, user))


@router.post("/models/select", response_model=ModelsResponse)
def select_model(
    model_name: str = Query(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ModelsResponse:
    asset = model_registry_service.select_model(db, user, model_name)
    return ModelsResponse(
        message=f"已切换当前模型：{asset.display_name or asset.name}",
        data=model_registry_service.build_models_data(db, user),
    )


@router.post("/models/delete", response_model=ModelsResponse)
def delete_model(
    payload: ModelDeleteRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ModelsResponse:
    asset = model_registry_service.delete_model(db, user, payload.model_name)
    return ModelsResponse(
        message=f"已删除模型：{asset.name}",
        data=model_registry_service.build_models_data(db, user),
    )


@router.get("/models/{model_name}/download")
def download_model(
    model_name: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    archive, filename = model_registry_service.download_model(db, user, model_name)
    return FileResponse(
        path=str(archive),
        media_type="application/zip",
        filename=filename,
        background=BackgroundTask(lambda: archive.unlink(missing_ok=True)),
    )
