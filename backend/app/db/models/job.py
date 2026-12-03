from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from ...core.ids import ulid
from ...core.time import utcnow
from ..base import Base

JOB_STATUSES = "'queued','running','cancelling','completed','failed','cancelled','interrupted'"


class TrainingJob(Base):
    __tablename__ = "training_jobs"
    __table_args__ = (
        CheckConstraint(f"status IN ({JOB_STATUSES})", name="status"),
        Index("ix_training_jobs_status_created", "status", "created_at"),
        Index("ix_training_jobs_owner_created", "owner_user_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(26), primary_key=True, default=ulid)
    owner_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset_id: Mapped[Optional[str]] = mapped_column(
        String(26), ForeignKey("datasets.id", ondelete="SET NULL"), nullable=True
    )
    dataset_name_snapshot: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="queued")
    progress: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    stage: Mapped[str] = mapped_column(String(32), nullable=False, default="")
    message: Mapped[str] = mapped_column(Text, nullable=False, default="")
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    current_epoch: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    total_epochs: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    params_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    result_model_id: Mapped[Optional[str]] = mapped_column(
        String(26), ForeignKey("model_assets.id", ondelete="SET NULL"), nullable=True
    )
    result_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    metrics_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    output_tail: Mapped[str] = mapped_column(Text, nullable=False, default="")
    log_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    pid: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    cancel_requested: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class AugmentationJob(Base):
    __tablename__ = "augmentation_jobs"
    __table_args__ = (
        CheckConstraint(f"status IN ({JOB_STATUSES})", name="status"),
        Index("ix_augmentation_jobs_status_created", "status", "created_at"),
        Index("ix_augmentation_jobs_dataset_created", "dataset_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(26), primary_key=True, default=ulid)
    owner_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset_id: Mapped[Optional[str]] = mapped_column(
        String(26), ForeignKey("datasets.id", ondelete="SET NULL"), nullable=True
    )
    dataset_name_snapshot: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="queued")
    progress: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    stage: Mapped[str] = mapped_column(String(32), nullable=False, default="")
    message: Mapped[str] = mapped_column(Text, nullable=False, default="")
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    params_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    result_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    output_tail: Mapped[str] = mapped_column(Text, nullable=False, default="")
    log_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    pid: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    cancel_requested: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
