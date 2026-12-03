from __future__ import annotations

from typing import List

from pydantic import BaseModel

from .auth import UserProfile
from .common import ApiEnvelope


class ToggleRequest(BaseModel):
    value: bool


class UsersData(BaseModel):
    current_user: UserProfile
    users: List[UserProfile]


class UsersResponse(ApiEnvelope[UsersData]):
    pass
