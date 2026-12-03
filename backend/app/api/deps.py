from __future__ import annotations

from typing import Optional

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from ..core.errors import Forbidden, Unauthorized
from ..db.models import User
from ..db.session import get_db
from ..services import auth_service


def get_optional_user(
    x_auth_token: Optional[str] = Header(default=None, alias="X-Auth-Token"),
    db: Session = Depends(get_db),
) -> Optional[User]:
    return auth_service.get_user_by_token(db, x_auth_token)


def get_current_user(user: Optional[User] = Depends(get_optional_user)) -> User:
    if user is None:
        raise Unauthorized("请先登录。")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise Forbidden("需要管理员权限。")
    return user
