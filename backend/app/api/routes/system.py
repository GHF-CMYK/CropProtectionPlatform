from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...db.models import User
from ...db.session import get_db
from ...schemas.common import ApiEnvelope
from ...services import model_registry_service
from ..deps import get_optional_user

router = APIRouter(tags=["system"])


def health_payload(db: Session, user: Optional[User]) -> dict:
    return model_registry_service.health_payload(db, user)


@router.get("/", response_model=ApiEnvelope[dict])
@router.get("/health", response_model=ApiEnvelope[dict])
def health(
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> ApiEnvelope[dict]:
    return ApiEnvelope(message="服务可用", data=health_payload(db, user))
