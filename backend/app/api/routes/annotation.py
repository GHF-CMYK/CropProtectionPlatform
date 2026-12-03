from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ...core.config import get_settings
from ...core.errors import BadRequest, NotFound
from ...db.models import User
from ...db.session import get_db
from ...schemas.datasets import (
    AnnotationAugmentRequest,
    AnnotationAugmentResponse,
    AnnotationClassCreateRequest,
    AnnotationClassDeleteRequest,
    AnnotationClassesResponse,
    AnnotationSaveResponse,
    AnnotationSourceImageDetailResponse,
)
from ...services import annotation_service, augmentation_service, dataset_service
from ...services.storage import dataset_store
from ..deps import get_current_user

router = APIRouter(tags=["annotation"])


@router.post("/annotation/source-images/upload", response_model=AnnotationClassesResponse)
async def upload_annotation_source_images(
    files: list[UploadFile] = File(...),
    dataset_name: Optional[str] = Form(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnnotationClassesResponse:
    if not files:
        raise BadRequest("请至少上传一张图片。")
    items = [
        (file.filename or "", file.content_type, await file.read()) for file in files
    ]
    key, imported_count = annotation_service.import_source_images(
        db, dataset_name, user, items
    )
    return dataset_service.build_classes_response(
        db, user, key, message=f"已导入 {imported_count} 张原始图片到数据集：{key}"
    )


@router.get("/annotation/source-images/{dataset_name}/{image_name}")
def download_annotation_source_image(
    dataset_name: str,
    image_name: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    key = dataset_service.ensure_access(db, dataset_name, user, allow_auto_create=False)
    layout = dataset_store.structure(key)
    source_name = Path(image_name or "").name
    if not source_name:
        raise NotFound("原始图片不存在。")
    image_path = layout["images_raw"] / source_name
    if not image_path.exists() or not image_path.is_file():
        raise NotFound(f"原始图片不存在：{source_name}")
    return FileResponse(
        path=str(image_path),
        filename=image_path.name,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
        },
    )


@router.get(
    "/annotation/source-images/{dataset_name}/{image_name}/detail",
    response_model=AnnotationSourceImageDetailResponse,
)
def get_annotation_source_image_detail(
    dataset_name: str,
    image_name: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnnotationSourceImageDetailResponse:
    data = annotation_service.get_image_detail(db, dataset_name, image_name, user)
    return AnnotationSourceImageDetailResponse(
        message="原始图片标注详情已就绪。", data=data
    )


@router.post(
    "/annotation/source-images/{dataset_name}/{image_name}/delete",
    response_model=AnnotationClassesResponse,
)
def delete_annotation_source_image(
    dataset_name: str,
    image_name: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnnotationClassesResponse:
    source_name = Path(image_name or "").name
    key = annotation_service.delete_source_image(db, dataset_name, image_name, user)
    return dataset_service.build_classes_response(
        db, user, key, message=f"图片已删除：{source_name}"
    )


@router.post("/annotation/classes", response_model=AnnotationClassesResponse)
def create_annotation_class(
    payload: AnnotationClassCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnnotationClassesResponse:
    key, class_name, created = annotation_service.append_class(
        db, payload.dataset_name, user, payload.class_name
    )
    dataset_service.schedule_class_advice(key, class_name, user.id)
    action = "类别已添加，建议正在后台生成" if created else "类别已存在，建议正在后台补全"
    return dataset_service.build_classes_response(
        db, user, key, message=f"{action}：{class_name}"
    )


@router.post("/annotation/classes/delete", response_model=AnnotationClassesResponse)
def remove_annotation_class(
    payload: AnnotationClassDeleteRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnnotationClassesResponse:
    key, class_name = annotation_service.delete_class(
        db, payload.dataset_name, user, payload.class_name
    )
    return dataset_service.build_classes_response(
        db, user, key, message=f"类别已删除：{class_name}"
    )


@router.post("/annotation/augment", response_model=AnnotationAugmentResponse)
def augment_annotation_dataset(
    payload: AnnotationAugmentRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnnotationAugmentResponse:
    settings = get_settings()
    copies = payload.copies if payload.copies is not None else settings.augment_copies
    train_ratio = (
        payload.train_ratio if payload.train_ratio is not None else settings.augment_train_ratio
    )
    seed = payload.seed if payload.seed is not None else settings.augment_seed

    if copies < 1:
        raise BadRequest("增强份数至少要为 1。")
    if not 0.1 <= train_ratio <= 0.95:
        raise BadRequest("训练集比例必须在 0.1 到 0.95 之间。")

    data = augmentation_service.rebuild_train_val_split(
        db, payload.dataset_name, user, train_ratio, seed, copies
    )
    return AnnotationAugmentResponse(message="数据集增强与划分已完成。", data=data)


@router.post("/annotation/save", response_model=AnnotationSaveResponse)
async def save_annotation(
    annotations: str = Form(...),
    dataset_name: Optional[str] = Form(default=None),
    source_filename: Optional[str] = Form(default=None),
    file: Optional[UploadFile] = File(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnnotationSaveResponse:
    if file is not None:
        annotation_service.ensure_image_content_type(file.content_type)
        image_bytes = await file.read()
        if not image_bytes:
            raise BadRequest("上传的标注图片为空。")
        resolved_filename = file.filename or source_filename or "annotation_image.jpg"
    elif source_filename:
        key = dataset_service.ensure_write_access(
            db, dataset_name, user, allow_auto_create=False
        )
        layout = dataset_store.structure(key)
        source_name = Path(source_filename).name
        image_path = layout["images_raw"] / source_name
        if not image_path.exists() or not image_path.is_file():
            raise NotFound(f"原始图片不存在：{source_name}")
        image_bytes = image_path.read_bytes()
        resolved_filename = source_name
    else:
        raise BadRequest("请上传标注图片，或指定已有原始图片。")

    items = annotation_service.parse_annotations(annotations)
    saved = annotation_service.save_annotation_files(
        db,
        resolved_filename,
        image_bytes,
        items,
        dataset_name,
        user,
        source_filename=source_filename,
    )
    return AnnotationSaveResponse(message="标注已按 YOLO 格式保存", data=saved)
