from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy.orm import Session

from ...db.models import User
from ...db.session import get_db
from ...schemas.admin import AdminConsoleResponse
from ...schemas.datasets import AnnotationClassesResponse
from ...services import admin_service
from ..deps import require_admin

router = APIRouter(tags=["admin"])


@router.get("/admin/console", response_model=AdminConsoleResponse)
def admin_console(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminConsoleResponse:
    return admin_service.build_console(db, admin)


@router.post("/admin/models/upload", response_model=AdminConsoleResponse)
async def admin_upload_model(
    model_file: UploadFile = File(...),
    labels_file: Optional[UploadFile] = File(default=None),
    metadata_file: Optional[UploadFile] = File(default=None),
    activate: bool = Form(default=False),
    is_public: bool = Form(default=True),
    display_name: Optional[str] = Form(default=None),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminConsoleResponse:
    return admin_service.admin_upload_model(
        db,
        admin,
        model_bytes=await model_file.read(),
        model_filename=model_file.filename or "model.onnx",
        labels_bytes=await labels_file.read() if labels_file is not None else None,
        metadata_bytes=await metadata_file.read() if metadata_file is not None else None,
        activate=activate,
        is_public=is_public,
        display_name=display_name,
    )


@router.post("/admin/datasets/upload", response_model=AnnotationClassesResponse)
async def admin_upload_dataset(
    dataset_file: UploadFile = File(...),
    dataset_name: Optional[str] = Form(default=None),
    is_public: bool = Form(default=True),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AnnotationClassesResponse:
    return admin_service.admin_upload_dataset(
        db,
        admin,
        archive_bytes=await dataset_file.read(),
        archive_filename=dataset_file.filename or "",
        dataset_name=dataset_name,
        is_public=is_public,
    )


@router.post("/admin/augmentations/upload", response_model=AdminConsoleResponse)
async def admin_upload_augmentation_script(
    script_file: UploadFile = File(...),
    activate: bool = Form(default=True),
    display_name: Optional[str] = Form(default=None),
    version: Optional[str] = Form(default=None),
    dataset_types: Optional[str] = Form(default=None),
    description: Optional[str] = Form(default=None),
    author: Optional[str] = Form(default=None),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminConsoleResponse:
    return admin_service.admin_upload_augmentation_script(
        db,
        admin,
        script_bytes=await script_file.read(),
        script_filename=script_file.filename or "",
        activate=activate,
        display_name=display_name,
        version=version,
        dataset_types=dataset_types,
        description=description,
        author=author,
    )


@router.post("/admin/augmentations/select", response_model=AdminConsoleResponse)
def admin_select_augmentation_script(
    script_name: Optional[str] = Query(default=None),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminConsoleResponse:
    return admin_service.admin_select_augmentation_script(db, admin, script_name)


@router.delete("/admin/augmentations/{script_name}", response_model=AdminConsoleResponse)
def admin_delete_augmentation_script(
    script_name: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminConsoleResponse:
    return admin_service.admin_delete_augmentation_script(db, admin, script_name)
