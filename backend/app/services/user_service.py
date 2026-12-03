from __future__ import annotations

import shutil
from pathlib import Path
from typing import List

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.errors import BadRequest, NotFound
from ..core.paths import ensure_within
from ..db.models import Dataset, KnowledgeEntry, ModelAsset, User
from ..db.repositories.users import SessionRepository, UserRepository
from ..schemas.auth import UserProfile
from ..schemas.users import UsersData


def build_profile(db: Session, user: User) -> UserProfile:
    repo = UserRepository(db)
    return UserProfile(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        role=user.role,
        dataset_count=repo.dataset_count(user.id),
        model_count=repo.model_count(user.id),
        is_disabled=user.is_disabled,
        is_flagged=user.is_flagged,
    )


def list_users(db: Session) -> List[UserProfile]:
    repo = UserRepository(db)
    return [build_profile(db, user) for user in repo.list_all()]


def _get_target(db: Session, user_id: int) -> User:
    target = UserRepository(db).get(user_id)
    if target is None:
        raise NotFound(f"用户不存在：{user_id}")
    return target


def build_users_data(db: Session, actor: User) -> UsersData:
    return UsersData(
        current_user=build_profile(db, actor),
        users=list_users(db),
    )


def set_disabled(db: Session, actor: User, user_id: int, value: bool) -> User:
    target = _get_target(db, user_id)
    if target.id == actor.id:
        raise BadRequest("不能禁用当前登录的管理员账号。")
    if target.role == "admin":
        raise BadRequest("不能禁用管理员账号。")
    target.is_disabled = bool(value)
    if value:
        SessionRepository(db).delete_for_user(target.id)
    db.commit()
    return target


def set_flagged(db: Session, actor: User, user_id: int, value: bool) -> User:
    target = _get_target(db, user_id)
    target.is_flagged = bool(value)
    db.commit()
    return target


def _remove_dir(path_value: str | None, root: Path) -> None:
    if not path_value:
        return
    try:
        resolved = ensure_within(root, Path(path_value))
    except Exception:
        return
    if resolved.exists() and resolved.is_dir():
        shutil.rmtree(resolved, ignore_errors=True)


def delete_user(db: Session, actor: User, user_id: int) -> dict:
    target = _get_target(db, user_id)
    if target.id == actor.id:
        raise BadRequest("不能删除当前登录的管理员账号。")
    if target.role == "admin":
        raise BadRequest("不能删除管理员账号。")

    settings = get_settings()
    datasets = list(db.scalars(select(Dataset).where(Dataset.owner_id == target.id)))
    models = list(db.scalars(select(ModelAsset).where(ModelAsset.owner_id == target.id)))
    dataset_names = [item.name for item in datasets]
    dataset_dirs = [item.storage_dir for item in datasets]
    model_dirs = [item.storage_dir for item in models]

    if dataset_names:
        db.execute(delete(KnowledgeEntry).where(KnowledgeEntry.dataset_name.in_(dataset_names)))

    db.delete(target)
    db.commit()

    for directory in dataset_dirs:
        _remove_dir(directory, settings.annotation_datasets_root)
    for directory in model_dirs:
        _remove_dir(directory, settings.models_dir)

    return {
        "username": target.username,
        "dataset_count": len(datasets),
        "model_count": len(models),
    }
