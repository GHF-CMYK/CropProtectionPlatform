from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import AppSetting, ModelAsset, User, UserModelPreference


class ModelAssetRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, model_id: str) -> Optional[ModelAsset]:
        return self.db.get(ModelAsset, model_id)

    def get_by_name(self, name: str) -> Optional[ModelAsset]:
        return self.db.scalar(select(ModelAsset).where(ModelAsset.name == name))

    def list_all(self) -> List[ModelAsset]:
        return list(self.db.scalars(select(ModelAsset).order_by(ModelAsset.created_at)))

    def accessible_for(self, user: User) -> List[ModelAsset]:
        query = select(ModelAsset)
        if user.role != "admin":
            query = query.where(
                (ModelAsset.owner_id == user.id) | (ModelAsset.visibility == "public")
            )
        return list(self.db.scalars(query.order_by(ModelAsset.created_at)))

    def add(self, asset: ModelAsset) -> ModelAsset:
        self.db.add(asset)
        return asset

    def delete(self, asset: ModelAsset) -> None:
        self.db.delete(asset)

    def count_for_owner(self, user_id: int) -> int:
        return len(list(self.db.scalars(select(ModelAsset).where(ModelAsset.owner_id == user_id))))


class UserModelPreferenceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: int) -> Optional[UserModelPreference]:
        return self.db.get(UserModelPreference, user_id)

    def set(self, user_id: int, model_id: Optional[str]) -> UserModelPreference:
        row = self.get(user_id)
        if row is None:
            row = UserModelPreference(user_id=user_id, model_id=model_id)
            self.db.add(row)
        else:
            row.model_id = model_id
        self.db.commit()
        return row


class AppSettingRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, key: str):
        row = self.db.get(AppSetting, key)
        return row.value_json if row else None

    def set(self, key: str, value) -> None:
        row = self.db.get(AppSetting, key)
        if row is None:
            row = AppSetting(key=key, value_json=value)
            self.db.add(row)
        else:
            row.value_json = value
        self.db.commit()
