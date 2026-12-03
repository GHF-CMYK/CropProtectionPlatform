"""Long-lived service singletons (inference cache, AI client)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Optional

from ..db.repositories.models import ModelAssetRepository
from ..db.session import get_session_factory
from .ai_advice_service import AiAdviceService
from .inference_service import InferenceService
from .storage import asset_paths


def _resolve_onnx_path(model_name: str) -> Optional[Path]:
    with get_session_factory()() as db:
        asset = ModelAssetRepository(db).get_by_name(model_name)
        if asset is None:
            return None
        return asset_paths.onnx_path(asset)


@lru_cache(maxsize=1)
def get_inference_service() -> InferenceService:
    service = InferenceService(initialize_default=False)
    service.model_path_resolver = _resolve_onnx_path
    return service


@lru_cache(maxsize=1)
def get_ai_service() -> AiAdviceService:
    return AiAdviceService()


def clear_inference_cache(model_name: str) -> None:
    service = get_inference_service()
    with service._state_lock:  # noqa: SLF001 - internal cache invalidation
        service.sessions.pop(model_name, None)
        service.class_name_cache.pop(model_name, None)
        service.input_size_cache.pop(model_name, None)
        service.session_metadata_cache.pop(model_name, None)
        service.model_errors.pop(model_name, None)
