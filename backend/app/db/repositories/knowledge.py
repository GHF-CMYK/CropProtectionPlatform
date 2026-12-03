from __future__ import annotations

import re
from typing import Dict, List, Optional

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ...core.ids import ulid
from ...core.time import utcnow
from ..models import KnowledgeEntry


def normalize_knowledge_key(value: str) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def infer_generation_mode(source: Optional[str]) -> str:
    text = str(source or "").lower()
    if "vision" in text:
        return "vision"
    if "ai" in text or "remote" in text:
        return "remote"
    if "knowledge" in text:
        return "knowledge-base"
    return "builtin"


class KnowledgeRepository:
    """Dict-based adapter matching the legacy KnowledgeStore interface."""

    CLASS_ENTRY_TYPE = "annotation-class"

    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _to_entry(row: KnowledgeEntry) -> Dict[str, object]:
        return {
            "id": row.id,
            "dataset_name": row.dataset_name,
            "entry_type": row.entry_type,
            "entry_key": row.entry_key,
            "class_name": row.entry_key,
            "normalized_key": row.normalized_key,
            "title": row.title or row.entry_key,
            "summary": row.summary,
            "advice": [str(item) for item in (row.advice_json or []) if str(item).strip()],
            "source": row.source or "builtin",
            "detail": row.detail,
            "generation_mode": row.generation_mode or infer_generation_mode(row.source),
            "metadata": row.metadata_json or {},
            "generated_by_user_id": row.generated_by_user_id,
            "created_at": row.created_at.isoformat(timespec="seconds") if row.created_at else "",
            "updated_at": row.updated_at.isoformat(timespec="seconds") if row.updated_at else "",
        }

    def get_entry(self, dataset_name: str, entry_type: str, entry_key: str) -> Optional[Dict[str, object]]:
        row = self.db.scalar(
            select(KnowledgeEntry).where(
                KnowledgeEntry.dataset_name == str(dataset_name),
                KnowledgeEntry.entry_type == str(entry_type),
                KnowledgeEntry.entry_key == str(entry_key),
            )
        )
        return self._to_entry(row) if row else None

    def get_latest_entry(self, entry_type: str, entry_key: str) -> Optional[Dict[str, object]]:
        row = self.db.scalar(
            select(KnowledgeEntry)
            .where(
                KnowledgeEntry.entry_type == str(entry_type),
                KnowledgeEntry.entry_key == str(entry_key),
            )
            .order_by(KnowledgeEntry.updated_at.desc())
            .limit(1)
        )
        return self._to_entry(row) if row else None

    def list_entries(self, dataset_name: str, entry_type: Optional[str] = None) -> List[Dict[str, object]]:
        query = select(KnowledgeEntry).where(KnowledgeEntry.dataset_name == str(dataset_name))
        if entry_type:
            query = query.where(KnowledgeEntry.entry_type == str(entry_type))
        return [self._to_entry(row) for row in self.db.scalars(query.order_by(KnowledgeEntry.updated_at.desc()))]

    def upsert_entry(
        self,
        dataset_name: str,
        entry_type: str,
        entry_key: str,
        summary: str,
        advice: List[str],
        source: str,
        detail: Optional[str] = None,
        generated_by_user_id: Optional[str] = None,
        generation_mode: Optional[str] = None,
        metadata: Optional[Dict[str, object]] = None,
        title: Optional[str] = None,
    ) -> None:
        safe_advice = [str(item).strip() for item in advice if str(item).strip()]
        safe_summary = str(summary or "").strip()
        if not safe_summary or not safe_advice:
            return
        row = self.db.scalar(
            select(KnowledgeEntry).where(
                KnowledgeEntry.dataset_name == str(dataset_name),
                KnowledgeEntry.entry_type == str(entry_type),
                KnowledgeEntry.entry_key == str(entry_key),
            )
        )
        now = utcnow()
        if row is None:
            row = KnowledgeEntry(
                id=ulid(),
                dataset_name=str(dataset_name),
                entry_type=str(entry_type),
                entry_key=str(entry_key),
                created_at=now,
            )
            self.db.add(row)
        row.normalized_key = normalize_knowledge_key(entry_key)
        row.title = str(title or entry_key)
        row.summary = safe_summary
        row.advice_json = safe_advice
        row.source = str(source or "builtin")
        row.detail = str(detail or "").strip() or None
        row.generation_mode = str(generation_mode or infer_generation_mode(source))
        row.metadata_json = metadata
        row.generated_by_user_id = generated_by_user_id
        row.updated_at = now
        self.db.commit()

    def delete_entry(self, dataset_name: str, entry_type: str, entry_key: str) -> None:
        self.db.execute(
            delete(KnowledgeEntry).where(
                KnowledgeEntry.dataset_name == str(dataset_name),
                KnowledgeEntry.entry_type == str(entry_type),
                KnowledgeEntry.entry_key == str(entry_key),
            )
        )
        self.db.commit()

    def delete_dataset_entries(self, dataset_name: str) -> None:
        self.db.execute(delete(KnowledgeEntry).where(KnowledgeEntry.dataset_name == str(dataset_name)))
        self.db.commit()
