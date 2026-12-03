"""Import all ORM models so `Base.metadata` is complete for Alembic."""

from .augmentation import AugmentationScript
from .dataset import Dataset
from .job import AugmentationJob, TrainingJob
from .knowledge import KnowledgeEntry
from .model_asset import ModelAsset
from .session import AuthSession
from .setting import AppSetting
from .user import User, UserModelPreference

__all__ = [
    "AugmentationJob",
    "AugmentationScript",
    "AuthSession",
    "AppSetting",
    "Dataset",
    "KnowledgeEntry",
    "ModelAsset",
    "TrainingJob",
    "User",
    "UserModelPreference",
]
