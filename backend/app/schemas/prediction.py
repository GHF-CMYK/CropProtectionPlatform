from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field

from .common import ApiEnvelope


class PredictionItem(BaseModel):
    label: str
    confidence: float
    bbox: Optional[List[float]] = None


class AiAdviceData(BaseModel):
    disease_label: str
    summary: str
    advice: List[str]
    source: str
    detail: Optional[str] = None


class PredictData(BaseModel):
    filename: str
    model_name: Optional[str] = None
    predicted_class: str
    predicted_index: int
    confidence: float
    top_predictions: List[PredictionItem]
    detections: List[PredictionItem]
    ai_advice: Optional[AiAdviceData] = None
    ai_advice_included: bool = True
    prediction_ms: Optional[int] = None
    advice_ms: Optional[int] = None


class PredictResponse(ApiEnvelope[PredictData]):
    pass


class AiRecommendationRequest(BaseModel):
    disease_label: str = ""
    dataset_name: Optional[str] = None
    confidence: Optional[float] = None
    top_predictions: List[PredictionItem] = Field(default_factory=list)


class AiRecommendationResponse(ApiEnvelope[AiAdviceData]):
    pass
