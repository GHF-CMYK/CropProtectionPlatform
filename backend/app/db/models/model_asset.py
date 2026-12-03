from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from ...core.ids import ulid
from ...core.time import utcnow
from ..base import Base


class ModelAsset(Base):
    __tablename__ = "model_assets"
    __table_args__ = (
        CheckConstraint("visibility IN ('public','private')", name="visibility"),
        CheckConstraint("source IN ('upload','training','legacy')", name="source"),
        Index("ix_model_assets_owner_visibility", "owner_id", "visibility"),
    )

    id: Mapped[str] = mapped_column(String(26), primary_key=True, default=ulid)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    owner_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    visibility: Mapped[str] = mapped_column(String(8), nullable=False, default="private")
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="upload")
    storage_dir: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    onnx_filename: Mapped[str] = mapped_column(String(255), nullable=False, default="model.onnx")
    labels_filename: Mapped[str] = mapped_column(String(255), nullable=False, default="labels.json")
    meta_filename: Mapped[str] = mapped_column(String(255), nullable=False, default="meta.json")
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    checksum_sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)
