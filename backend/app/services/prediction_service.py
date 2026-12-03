from __future__ import annotations

import time
from datetime import datetime
from io import BytesIO
from typing import Dict, List, Optional

from PIL import Image
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from ..core.errors import BadRequest
from ..db.models import User
from ..schemas.prediction import (
    AiAdviceData,
    AiRecommendationRequest,
    PredictData,
    PredictionItem,
)
from . import model_registry_service
from .knowledge_base_service import build_knowledge_service
from .runtime import get_inference_service

NO_DETECTION = "No detection"


def _as_items(values) -> List[PredictionItem]:
    items: List[PredictionItem] = []
    for value in values or []:
        if isinstance(value, PredictionItem):
            items.append(value)
        elif isinstance(value, dict):
            items.append(
                PredictionItem(
                    label=str(value.get("label") or ""),
                    confidence=float(value.get("confidence") or 0.0),
                    bbox=value.get("bbox"),
                )
            )
    return items


def _generate_advice(
    db: Session,
    disease_label: str,
    confidence: float,
    top_predictions: List[dict],
    image_bytes: Optional[bytes],
    image_content_type: Optional[str],
    dataset_name: Optional[str],
) -> AiAdviceData:
    service = build_knowledge_service(db)
    return service.generate_ai_advice(
        disease_label=disease_label,
        confidence=confidence,
        top_predictions=top_predictions,
        image_bytes=image_bytes,
        image_content_type=image_content_type,
        dataset_name=dataset_name,
    )


async def predict(
    db: Session,
    user: User,
    *,
    image_bytes: bytes,
    filename: str,
    content_type: Optional[str],
    model_name: Optional[str] = None,
    dataset_name: Optional[str] = None,
    confidence_threshold: Optional[float] = None,
    include_ai_advice: bool = True,
    realtime_mode: bool = False,
) -> PredictData:
    asset = model_registry_service.resolve_for_user(db, user, model_name)
    include_ai_advice = bool(include_ai_advice and not realtime_mode)

    started = time.perf_counter()
    try:
        prediction = await run_in_threadpool(
            get_inference_service().predict,
            image_bytes,
            asset.name,
            confidence_threshold,
            bool(realtime_mode or confidence_threshold is None),
        )
    except RuntimeError as exc:
        raise BadRequest(str(exc)) from exc
    prediction_ms = int((time.perf_counter() - started) * 1000)

    advice: Optional[AiAdviceData] = None
    advice_ms: Optional[int] = None
    if include_ai_advice:
        advice_started = time.perf_counter()
        advice = await run_in_threadpool(
            _generate_advice,
            db,
            str(prediction.get("predicted_class") or NO_DETECTION),
            float(prediction.get("confidence") or 0.0),
            list(prediction.get("top_predictions") or []),
            image_bytes,
            content_type,
            dataset_name,
        )
        advice_ms = int((time.perf_counter() - advice_started) * 1000)

    return PredictData(
        filename=filename or "unknown",
        model_name=prediction.get("model_name") or asset.name,
        predicted_class=str(prediction.get("predicted_class") or NO_DETECTION),
        predicted_index=int(prediction.get("predicted_index") or 0),
        confidence=float(prediction.get("confidence") or 0.0),
        top_predictions=_as_items(prediction.get("top_predictions")),
        detections=_as_items(prediction.get("detections")),
        ai_advice=advice,
        ai_advice_included=include_ai_advice,
        prediction_ms=prediction_ms,
        advice_ms=advice_ms,
    )


def recommendation(db: Session, payload: AiRecommendationRequest) -> AiAdviceData:
    return _generate_advice(
        db,
        payload.disease_label,
        float(payload.confidence or 0.0),
        [item.model_dump() for item in payload.top_predictions],
        None,
        None,
        payload.dataset_name,
    )


async def attention_snapshot(
    db: Session,
    user: User,
    *,
    image_bytes: bytes,
    filename: str,
    content_type: Optional[str],
    model_name: Optional[str] = None,
    dataset_name: Optional[str] = None,
    confidence_threshold: Optional[float] = None,
) -> Dict[str, object]:
    asset = model_registry_service.resolve_for_user(db, user, model_name)

    started = time.perf_counter()
    try:
        prediction = await run_in_threadpool(
            get_inference_service().predict,
            image_bytes,
            asset.name,
            confidence_threshold,
            bool(confidence_threshold is None),
        )
    except RuntimeError as exc:
        raise BadRequest(str(exc)) from exc
    prediction_ms = int((time.perf_counter() - started) * 1000)

    with Image.open(BytesIO(image_bytes)) as image:
        image_width, image_height = image.size

    detections = list(prediction.get("detections") or [])
    top_predictions = list(prediction.get("top_predictions") or [])
    primary = detections[0] if detections else (top_predictions[0] if top_predictions else {})
    label = str(primary.get("label") or prediction.get("predicted_class") or NO_DETECTION)
    confidence = max(
        0.0,
        min(float(primary.get("confidence") or prediction.get("confidence") or 0.0), 1.0),
    )

    bbox = primary.get("bbox")
    image_area = max(1.0, float(image_width * image_height))
    if isinstance(bbox, list) and len(bbox) >= 4:
        x1, y1, x2, y2 = [float(value or 0.0) for value in bbox[:4]]
        weight_ratio = max(
            0.0,
            min(((max(0.0, x2 - x1) * max(0.0, y2 - y1)) / image_area), 1.0),
        )
    else:
        weight_ratio = max(0.0, min(confidence * 0.78, 1.0))

    base_attention = max(confidence, weight_ratio * 0.64)
    stage_labels = ["纹理感知", "病斑定位", "区域聚合", "判定输出"]
    stage_offsets = [0.08, 0.11, 0.12, 0.09]
    stages = [
        {
            "rank": index + 1,
            "title": title,
            "score": round(max(0.04, min(base_attention * 0.76 + offset, 0.99)), 4),
        }
        for index, (title, offset) in enumerate(zip(stage_labels, stage_offsets))
    ]

    return {
        "label": label,
        "english_label": label.replace("_", " "),
        "attention_score": round(confidence, 4),
        "weight_ratio": round(weight_ratio, 4),
        "stages": stages,
        "model_name": prediction.get("model_name") or asset.name,
        "dataset_name": dataset_name,
        "prediction_ms": prediction_ms,
        "image": {
            "filename": filename or "snapshot.jpg",
            "width": image_width,
            "height": image_height,
        },
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
