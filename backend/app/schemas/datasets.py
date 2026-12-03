from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field

from .common import ApiEnvelope


class ClassAdviceData(BaseModel):
    class_name: str
    summary: str
    advice: List[str]
    source: str
    detail: Optional[str] = None
    generated_at: Optional[str] = None


class AnnotationClassTemplateItem(BaseModel):
    key: str
    label: str
    description: str
    class_count: int
    classes: List[str] = Field(default_factory=list)


class AnnotationDatasetItem(BaseModel):
    name: str
    is_public: bool = False
    is_official: bool = False
    can_write: bool = False
    image_count: int = 0
    owner_username: Optional[str] = None
    owner_display_name: Optional[str] = None


class AnnotationSourceImageItem(BaseModel):
    name: str
    has_annotation: bool = False
    annotation_count: int = 0
    size_bytes: int = 0
    updated_at: Optional[str] = None


class AnnotationBoxItem(BaseModel):
    label: str
    x1: float
    y1: float
    x2: float
    y2: float
    source: str = "manual"


class AnnotationClassesData(BaseModel):
    selected_dataset: str
    available_datasets: List[str]
    available_dataset_items: List[AnnotationDatasetItem] = Field(default_factory=list)
    classes: List[str]
    class_templates: List[AnnotationClassTemplateItem] = Field(default_factory=list)
    class_advices: List[ClassAdviceData] = Field(default_factory=list)
    dataset_dir: str
    images_dir: str
    labels_dir: str
    source_pair_count: int
    source_image_count: int = 0
    annotated_source_count: int = 0
    source_images: List[AnnotationSourceImageItem] = Field(default_factory=list)
    train_pair_count: int
    val_pair_count: int
    selected_dataset_template_key: Optional[str] = None
    selected_dataset_is_public: bool = False
    selected_dataset_is_official: bool = False
    selected_dataset_owner_username: Optional[str] = None
    selected_dataset_owner_display_name: Optional[str] = None
    selected_dataset_can_write: bool = False


class AnnotationClassesResponse(ApiEnvelope[AnnotationClassesData]):
    pass


class AnnotationSourceImageDetailData(BaseModel):
    dataset_name: str
    image_name: str
    has_annotation: bool = False
    annotation_count: int = 0
    image_path: str
    label_path: str
    annotations: List[AnnotationBoxItem] = Field(default_factory=list)


class AnnotationSourceImageDetailResponse(ApiEnvelope[AnnotationSourceImageDetailData]):
    pass


class AnnotationDatasetCreateRequest(BaseModel):
    dataset_name: str
    source_dataset: Optional[str] = None
    is_public: bool = False
    class_template_key: Optional[str] = None


class AnnotationDatasetDeleteRequest(BaseModel):
    dataset_name: str


class AnnotationClassCreateRequest(BaseModel):
    dataset_name: Optional[str] = None
    class_name: str


class AnnotationClassDeleteRequest(BaseModel):
    dataset_name: Optional[str] = None
    class_name: str


class AnnotationAugmentRequest(BaseModel):
    dataset_name: str
    copies: Optional[int] = None
    train_ratio: Optional[float] = None
    seed: Optional[int] = None


class AnnotationAugmentData(BaseModel):
    dataset_name: str
    source_count: int
    augmented_count: int
    total_count: int
    train_count: int
    val_count: int
    raw_images_dir: str
    train_images_dir: str
    val_images_dir: str


class AnnotationAugmentResponse(ApiEnvelope[AnnotationAugmentData]):
    pass


class AnnotationSaveData(BaseModel):
    dataset_name: str
    filename: str
    image_path: str
    label_path: str
    annotation_count: int
    saved_classes: List[str]


class AnnotationSaveResponse(ApiEnvelope[AnnotationSaveData]):
    pass
