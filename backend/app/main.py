"""FastAPI application factory.

Phase 1 keeps only cross-cutting concerns; domain routers are added in later
phases and included from `app.api.router`.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import inspect

from .api.router import router
from .core.config import get_settings
from .core.errors import AppError
from .core.logging import configure_logging
from .db.engine import build_engine
from .db.repositories.models import AppSettingRepository, ModelAssetRepository
from .db.session import get_session_factory
from .services import auth_service, model_registry_service
from .services.runtime import get_inference_service

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_application: FastAPI):
    settings = get_settings()
    engine = build_engine(settings.database_url, settings.database_connect_timeout)
    tables = set(inspect(engine).get_table_names())
    if "users" not in tables or "alembic_version" not in tables:
        raise RuntimeError(
            "数据库尚未迁移。请先执行：\n"
            "  backend\\.venv\\Scripts\\python.exe -m alembic -c backend/alembic.ini upgrade head\n"
            "或使用迁移命令：\n"
            "  backend\\.venv\\Scripts\\python.exe -m backend.app.cli migrate-legacy --replace"
        )

    db = get_session_factory()()
    try:
        auth_service.bootstrap(db)
        current = model_registry_service.global_current_model(db)
        if current is None:
            assets = ModelAssetRepository(db).list_all()
            if assets:
                preferred = next(
                    (asset for asset in assets if asset.name == settings.default_model_name),
                    assets[0],
                )
                AppSettingRepository(db).set(
                    model_registry_service.PLATFORM_DEFAULT_KEY, preferred.id
                )
                current = preferred
        if current is not None:
            try:
                get_inference_service().ensure_model_ready(current.name)
            except RuntimeError as exc:
                get_inference_service().load_error = str(exc)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.logs_dir)

    application = FastAPI(
        title=settings.api_title,
        version=settings.api_version,
        description="植物病害智能识别平台 API",
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(AppError)
    async def _handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "message": exc.message,
                "detail": exc.detail,
                "data": None,
            },
        )

    @application.exception_handler(RequestValidationError)
    async def _handle_validation(_request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "success": False,
                "message": "请求参数不合法。",
                "detail": exc.errors(),
                "data": None,
            },
        )

    @application.exception_handler(Exception)
    async def _handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": "服务器内部错误。",
                "detail": None,
                "data": None,
            },
        )

    application.include_router(router)
    return application


app = create_app()
