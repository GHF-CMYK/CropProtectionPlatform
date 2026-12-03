from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from ...core.errors import BadRequest
from ...db.models import User
from ...db.session import get_db
from ...schemas.prediction import (
    AiRecommendationRequest,
    AiRecommendationResponse,
    PredictResponse,
)
from ...services import prediction_service
from ...services.storage.validation import ensure_image_upload
from ..deps import get_current_user

router = APIRouter(tags=["prediction"])


@router.post("/ai/recommendation", response_model=AiRecommendationResponse)
def ai_recommendation(
    payload: AiRecommendationRequest,
    db: Session = Depends(get_db),
) -> AiRecommendationResponse:
    advice = prediction_service.recommendation(db, payload)
    return AiRecommendationResponse(message="智能建议已就绪。", data=advice)


@router.post("/predict", response_model=PredictResponse)
async def predict(
    file: UploadFile = File(...),
    model_name: Optional[str] = Query(default=None),
    include_ai_advice: bool = Query(default=True),
    dataset_name: Optional[str] = Query(default=None),
    confidence_threshold: Optional[float] = Query(default=None, ge=0.0, le=1.0),
    realtime_mode: bool = Query(default=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PredictResponse:
    ensure_image_upload(file.filename, file.content_type)
    image_bytes = await file.read()
    if not image_bytes:
        raise BadRequest("上传的文件为空。")
    data = await prediction_service.predict(
        db,
        user,
        image_bytes=image_bytes,
        filename=file.filename or "unknown",
        content_type=file.content_type,
        model_name=model_name,
        dataset_name=dataset_name,
        confidence_threshold=confidence_threshold,
        include_ai_advice=include_ai_advice,
        realtime_mode=realtime_mode,
    )
    return PredictResponse(message="识别完成", data=data)


@router.post("/attention/snapshot")
async def attention_snapshot(
    file: UploadFile = File(...),
    model_name: Optional[str] = Query(default=None),
    dataset_name: Optional[str] = Query(default=None),
    confidence_threshold: Optional[float] = Query(default=None, ge=0.0, le=1.0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    ensure_image_upload(file.filename, file.content_type)
    image_bytes = await file.read()
    if not image_bytes:
        raise BadRequest("上传的文件为空。")
    data = await prediction_service.attention_snapshot(
        db,
        user,
        image_bytes=image_bytes,
        filename=file.filename or "snapshot.jpg",
        content_type=file.content_type,
        model_name=model_name,
        dataset_name=dataset_name,
        confidence_threshold=confidence_threshold,
    )
    return {"success": True, "message": "关注度快照已生成", "data": data}
