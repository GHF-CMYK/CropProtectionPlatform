from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field

from .auth import UserProfile
from .common import ApiEnvelope
from .models import ManagedModelItem


class ManagedDatasetItem(BaseModel):
    name: str
    uploaded_at: Optional[str] = None
    is_public: bool = False
    is_official: bool = False
    can_manage: bool = False
    owner_username: Optional[str] = None
    owner_display_name: Optional[str] = None


class ManagedAugmentationItem(BaseModel):
    name: str
    size_bytes: int = 0
    uploaded_at: Optional[str] = None
    is_active: bool = False
    is_builtin: bool = False
    display_name: Optional[str] = None
    version: Optional[str] = None
    description: Optional[str] = None
    dataset_types: List[str] = Field(default_factory=list)
    author: Optional[str] = None


class AdminConsoleData(BaseModel):
    current_user: UserProfile
    current_model: Optional[str] = None
    available_models: List[str] = Field(default_factory=list)
    managed_models: List[ManagedModelItem] = Field(default_factory=list)
    managed_datasets: List[ManagedDatasetItem] = Field(default_factory=list)
    builtin_augmentation_script: Optional[str] = None
    active_augmentation_script: Optional[str] = None
    builtin_augmentation_item: Optional[ManagedAugmentationItem] = None
    managed_augmentation_scripts: List[ManagedAugmentationItem] = Field(default_factory=list)


class AdminConsoleResponse(ApiEnvelope[AdminConsoleData]):
    pass
