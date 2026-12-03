from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from .common import ApiEnvelope


class UserProfile(BaseModel):
    id: int
    username: str
    display_name: str
    role: str
    dataset_count: int = 0
    model_count: int = 0
    is_disabled: bool = False
    is_flagged: bool = False


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class RegisterRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)
    display_name: Optional[str] = Field(default=None, max_length=48)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=1, max_length=256)


class AuthSessionData(BaseModel):
    token: Optional[str] = None
    user: UserProfile


class AuthSessionResponse(ApiEnvelope[AuthSessionData]):
    pass
