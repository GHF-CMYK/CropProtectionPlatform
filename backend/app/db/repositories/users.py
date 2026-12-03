from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ...core.time import utcnow
from ..models import AuthSession, Dataset, ModelAsset, User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: int) -> Optional[User]:
        return self.db.get(User, user_id)

    def get_by_username(self, username: str) -> Optional[User]:
        return self.db.scalar(select(User).where(User.username == username))

    def list_all(self) -> List[User]:
        return list(self.db.scalars(select(User).order_by(User.created_at)))

    def add(self, user: User) -> User:
        self.db.add(user)
        return user

    def count_admins(self) -> int:
        return int(
            self.db.scalar(select(func.count()).select_from(User).where(User.role == "admin")) or 0
        )

    def primary_admin(self, exclude_id: Optional[str] = None) -> Optional[User]:
        query = select(User).where(User.role == "admin").order_by(User.created_at)
        if exclude_id:
            query = query.where(User.id != exclude_id)
        return self.db.scalar(query.limit(1))

    def dataset_count(self, user_id: int) -> int:
        return int(
            self.db.scalar(
                select(func.count()).select_from(Dataset).where(Dataset.owner_id == user_id)
            )
            or 0
        )

    def model_count(self, user_id: int) -> int:
        return int(
            self.db.scalar(
                select(func.count()).select_from(ModelAsset).where(ModelAsset.owner_id == user_id)
            )
            or 0
        )


class SessionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_token_hash(self, token_hash: str) -> Optional[AuthSession]:
        return self.db.scalar(select(AuthSession).where(AuthSession.token_hash == token_hash))

    def add(self, session_row: AuthSession) -> AuthSession:
        self.db.add(session_row)
        return session_row

    def delete(self, session_row: AuthSession) -> None:
        self.db.delete(session_row)

    def delete_for_user(self, user_id: int) -> None:
        self.db.execute(delete(AuthSession).where(AuthSession.user_id == user_id))

    def purge_expired(self, now: Optional[datetime] = None) -> None:
        self.db.execute(delete(AuthSession).where(AuthSession.expires_at < (now or utcnow())))
