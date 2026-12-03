from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ...core.ids import ulid
from ...core.time import utcnow
from ..base import Base


class KnowledgeEntry(Base):
    __tablename__ = "knowledge_entries"
    __table_args__ = (
        UniqueConstraint("dataset_name", "entry_type", "entry_key", name="dataset_entry"),
        Index("ix_knowledge_dataset_updated", "dataset_name", "entry_type", "updated_at"),
        Index("ix_knowledge_normalized", "entry_type", "normalized_key", "updated_at"),
    )

    id: Mapped[str] = mapped_column(String(26), primary_key=True, default=ulid)
    dataset_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    dataset_id: Mapped[Optional[str]] = mapped_column(
        String(26),
        ForeignKey("datasets.id", ondelete="SET NULL"),
        nullable=True,
    )
    entry_type: Mapped[str] = mapped_column(String(32), nullable=False)
    entry_key: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_key: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    advice_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="builtin")
    detail: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    generation_mode: Mapped[str] = mapped_column(String(32), nullable=False, default="builtin")
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    generated_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)
