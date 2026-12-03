from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field

from .common import ApiEnvelope


class ManagedModelItem(BaseModel):
    name: str
    display_name: Optional[str] = None
    size_bytes: int = 0
    uploaded_at: Optional[str] = None
    has_labels: bool = False
    has_metadata: bool = False
    is_active: bool = False
    is_public: bool = False
    is_official: bool = False
    can_manage: bool = False
    owner_username: Optional[str] = None
    owner_display_name: Optional[str] = None


class ModelAccessItem(BaseModel):
    name: str
    display_name: Optional[str] = None
    is_active: bool = False
    is_public: bool = False
    is_official: bool = False
    can_manage: bool = False
    owner_username: Optional[str] = None
    owner_display_name: Optional[str] = None


class ModelsData(BaseModel):
    current_model: Optional[str] = None
    available_models: List[str] = Field(default_factory=list)
    available_model_items: List[ModelAccessItem] = Field(default_factory=list)


class ModelsResponse(ApiEnvelope[ModelsData]):
    pass


class ModelDeleteRequest(BaseModel):
    model_name: str


class TrainingBaseItem(BaseModel):
    name: str
    label: str
    description: str = ""


class TrainingBasesData(BaseModel):
    models: List[TrainingBaseItem]
    default_model: str


class TrainingBasesResponse(BaseModel):
    success: bool = True
    data: TrainingBasesData


class ModelTrainRequest(BaseModel):
    dataset_name: str
    base_model: Optional[str] = None
    model_name: Optional[str] = None
    epochs: Optional[int] = None
    imgsz: Optional[int] = None
    train_ratio: Optional[float] = None


class ModelTrainData(BaseModel):
    dataset_name: str
    model_name: str
    base_model: str
    epochs: int
    imgsz: int
    train_count: int
    val_count: int
    classes: List[str]
    onnx_path: str
    labels_path: str
    run_dir: str
    precision: Optional[float] = None
    recall: Optional[float] = None
    map50: Optional[float] = None
    map50_95: Optional[float] = None
    training_summary: Optional[str] = None
    training_advice: List[str] = Field(default_factory=list)
    current_model: Optional[str] = None
    available_models: List[str] = Field(default_factory=list)


class ModelTrainResponse(ApiEnvelope[ModelTrainData]):
    pass


class ModelTrainTaskData(BaseModel):
    task_id: str
    dataset_name: str
    status: str
    progress: float
    stage: str
    message: str
    current_epoch: Optional[int] = None
    total_epochs: Optional[int] = None
    created_at: Optional[str] = None
    started_at: Optional[str] = None
    updated_at: Optional[str] = None
    eta_seconds: Optional[int] = None
    estimated_finish_at: Optional[str] = None
    error: Optional[str] = None
    result: Optional[ModelTrainData] = None


class ModelTrainTaskResponse(ApiEnvelope[ModelTrainTaskData]):
    pass
