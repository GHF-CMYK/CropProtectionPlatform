from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...db.models import User
from ...db.session import get_db
from ...schemas.users import ToggleRequest, UsersResponse
from ...services import user_service
from ..deps import require_admin

router = APIRouter(tags=["users"])


@router.get("/users", response_model=UsersResponse)
def list_users(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> UsersResponse:
    return UsersResponse(message="用户列表已加载。", data=user_service.build_users_data(db, admin))


@router.post("/admin/users/{user_id}/disabled", response_model=UsersResponse)
def set_user_disabled(
    user_id: int,
    payload: ToggleRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> UsersResponse:
    target = user_service.set_disabled(db, admin, user_id, payload.value)
    action = "已禁用" if payload.value else "已解除禁用"
    return UsersResponse(
        message=f"{action}用户：{target.username}",
        data=user_service.build_users_data(db, admin),
    )


@router.post("/admin/users/{user_id}/flagged", response_model=UsersResponse)
def set_user_flagged(
    user_id: int,
    payload: ToggleRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> UsersResponse:
    target = user_service.set_flagged(db, admin, user_id, payload.value)
    action = "已标记重点关注" if payload.value else "已取消重点关注"
    return UsersResponse(
        message=f"{action}：{target.username}",
        data=user_service.build_users_data(db, admin),
    )


@router.delete("/admin/users/{user_id}", response_model=UsersResponse)
def delete_user(
    user_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> UsersResponse:
    removed = user_service.delete_user(db, admin, user_id)
    return UsersResponse(
        message=(
            f"已删除用户 {removed['username']}，同步清理 "
            f"{removed['dataset_count']} 个数据集和 {removed['model_count']} 个模型。"
        ),
        data=user_service.build_users_data(db, admin),
    )
