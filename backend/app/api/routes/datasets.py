from __future__ import annotations

import tempfile
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from starlette.background import BackgroundTask

from ...core.errors import BadRequest, NotFound
from ...core.paths import ensure_within
from ...db.models import User
from ...db.session import get_db
from ...schemas.datasets import (
    AnnotationClassesResponse,
    AnnotationDatasetCreateRequest,
    AnnotationDatasetDeleteRequest,
)
from ...services import dataset_service
from ...services.storage import dataset_store
from ...services.storage.zip_utils import create_zip_archive
from ..deps import get_current_user

router = APIRouter(tags=["datasets"])


@router.get("/annotation/classes", response_model=AnnotationClassesResponse)
def annotation_classes(
    dataset: Optional[str] = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnnotationClassesResponse:
    return dataset_service.build_classes_response(db, user, dataset_name=dataset)


@router.post("/annotation/datasets", response_model=AnnotationClassesResponse)
def create_dataset(
    payload: AnnotationDatasetCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnnotationClassesResponse:
    key = dataset_service.create_dataset(
        db,
        payload.dataset_name,
        user,
        payload.source_dataset,
        payload.is_public,
        payload.class_template_key,
    )
    return dataset_service.build_classes_response(
        db, user, key, message=f"数据集已就绪：{key}"
    )


def _infer_dataset_name(relative_paths: List[str]) -> str:
    cleaned = [Path(str(item).replace("\\", "/")) for item in relative_paths if str(item).strip()]
    if not cleaned:
        return "dataset_import"
    tops = {path.parts[0] for path in cleaned if len(path.parts) > 1}
    if len(tops) == 1:
        return tops.pop()
    return cleaned[0].stem or "dataset_import"


@router.post("/annotation/datasets/import-folder", response_model=AnnotationClassesResponse)
async def import_dataset_from_folder(
    files: List[UploadFile] = File(...),
    relative_paths: List[str] = Form(...),
    dataset_name: Optional[str] = Form(default=None),
    is_public: bool = Form(default=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnnotationClassesResponse:
    if len(files) != len(relative_paths):
        raise BadRequest("上传文件与路径数量不一致。")

    inferred_name = dataset_name or _infer_dataset_name(relative_paths)
    with tempfile.TemporaryDirectory(prefix="dataset_folder_import_") as temp_dir_name:
        temp_dir = Path(temp_dir_name)
        upload_root = temp_dir / "upload"
        upload_root.mkdir(parents=True, exist_ok=True)
        for file, relative in zip(files, relative_paths):
            relative_path = Path(str(relative).replace("\\", "/"))
            if relative_path.is_absolute() or ".." in relative_path.parts:
                raise BadRequest("导入路径包含非法片段。")
            target = ensure_within(upload_root, upload_root / relative_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            data = await file.read()
            if not data:
                raise BadRequest("上传的文件为空。")
            target.write_bytes(data)
        source_root = dataset_store.resolve_source_root(upload_root)
        imported = dataset_service.import_source_root(
            db, inferred_name, source_root, user, is_public
        )

    visibility = "公开" if is_public else "私有"
    return dataset_service.build_classes_response(
        db, user, imported, message=f"已导入{visibility}数据集：{imported}"
    )


@router.post("/annotation/datasets/delete", response_model=AnnotationClassesResponse)
def remove_dataset(
    payload: AnnotationDatasetDeleteRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnnotationClassesResponse:
    key = dataset_store.safe_dataset_name(payload.dataset_name)
    next_dataset = dataset_service.delete_dataset(db, payload.dataset_name, user)
    return dataset_service.build_classes_response(
        db, user, next_dataset, message=f"数据集已删除：{key}"
    )


@router.get("/annotation/datasets/{dataset_name}/download")
def download_annotation_dataset(
    dataset_name: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    key = dataset_service.ensure_access(db, dataset_name, user, allow_auto_create=False)
    layout = dataset_store.structure(key)
    if not layout["dataset_dir"].exists():
        raise NotFound(f"数据集不存在：{key}")
    dataset_service.load_classes(db, key, user, allow_auto_create=False)

    archive = create_zip_archive(
        [(layout["dataset_dir"], Path(key))], prefix="dataset_download_"
    )
    return FileResponse(
        path=str(archive),
        media_type="application/zip",
        filename=f"{key}_dataset.zip",
        background=BackgroundTask(lambda: archive.unlink(missing_ok=True)),
    )
