from __future__ import annotations

from fastapi import APIRouter

from .routes import admin, annotation, auth, datasets, models, prediction, system, users

router = APIRouter()
router.include_router(system.router)
router.include_router(auth.router)
router.include_router(users.router)
router.include_router(admin.router)
router.include_router(models.router)
router.include_router(datasets.router)
router.include_router(annotation.router)
router.include_router(prediction.router)
