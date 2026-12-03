from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.orm import Session

from ...db.models import User
from ...db.session import get_db
from ...schemas.auth import (
    AuthSessionData,
    AuthSessionResponse,
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
)
from ...schemas.common import ApiEnvelope
from ...services import auth_service, user_service
from ..deps import get_current_user

router = APIRouter(tags=["auth"])


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else ""


@router.post("/auth/login", response_model=AuthSessionResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> AuthSessionResponse:
    user, token = auth_service.login(
        db,
        payload.username,
        payload.password,
        user_agent=request.headers.get("user-agent"),
        ip=_client_ip(request),
    )
    return AuthSessionResponse(
        message="登录成功",
        data=AuthSessionData(token=token, user=user_service.build_profile(db, user)),
    )


@router.post("/auth/register", response_model=AuthSessionResponse)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)) -> AuthSessionResponse:
    user, token = auth_service.register(
        db,
        payload.username,
        payload.password,
        payload.display_name,
        user_agent=request.headers.get("user-agent"),
        ip=_client_ip(request),
    )
    return AuthSessionResponse(
        message="注册成功",
        data=AuthSessionData(token=token, user=user_service.build_profile(db, user)),
    )


@router.get("/auth/session", response_model=AuthSessionResponse)
def session(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> AuthSessionResponse:
    return AuthSessionResponse(
        message="会话有效",
        data=AuthSessionData(token=None, user=user_service.build_profile(db, user)),
    )


@router.post("/auth/logout", response_model=ApiEnvelope[dict])
def logout(
    x_auth_token: Optional[str] = Header(default=None, alias="X-Auth-Token"),
    db: Session = Depends(get_db),
) -> ApiEnvelope[dict]:
    auth_service.logout(db, x_auth_token)
    return ApiEnvelope(message="已退出登录", data={"success": True})


@router.post("/auth/password", response_model=ApiEnvelope[dict])
def change_password(
    payload: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    x_auth_token: Optional[str] = Header(default=None, alias="X-Auth-Token"),
    db: Session = Depends(get_db),
) -> ApiEnvelope[dict]:
    auth_service.change_password(
        db, user, payload.current_password, payload.new_password, x_auth_token
    )
    return ApiEnvelope(message="密码已修改", data={"success": True})
