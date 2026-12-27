from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import DocumentCheck, Match


class CheckRepository:
    """Попытки анализа и найденные фрагменты. Все даты попыток хранятся в UTC."""

    def __init__(self, session: Session):
        self.session = session

    def history(self, document_id: int) -> list[DocumentCheck]:
        query = select(DocumentCheck).where(DocumentCheck.document_id == document_id)
        return list(self.session.scalars(query.order_by(DocumentCheck.id)))

    def start(self, document_id: int) -> DocumentCheck:
        """Повторный запрос возвращает текущую проверку. После сбоя создаётся новая."""
        history = self.history(document_id)
        if history and history[-1].status not in ("processing_error", "check_error"):
            return history[-1]
        item = DocumentCheck(document_id=document_id, status="processing",
                             started_at=datetime.now(timezone.utc).replace(tzinfo=None))
        self.session.add(item)
        self.session.flush()
        return item

    def fail(self, item: DocumentCheck, message: str, *, processing=False) -> None:
        if item.status != "processing" or not message.strip():
            raise ValueError("Нужна активная проверка и причина сбоя")
        item.status = "processing_error" if processing else "check_error"
        item.error_message = message.strip()
        item.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        self.session.flush()

    def finish(self, item: DocumentCheck, text_score: float, *,
               structural: float | None = None, semantic: float | None = None) -> None:
        """Сохраняет предоставленные значения. Само сравнение выполняется отдельно."""
        if item.status != "processing":
            raise ValueError("Проверка не выполняется")
        item.text_similarity = text_score
        item.structural_similarity = structural
        item.semantic_similarity = semantic
        item.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        item.status = "awaiting_review"
        self.session.flush()

    def add_match(self, item: DocumentCheck, match: Match) -> None:
        if match.source_document_id == item.document_id:
            raise ValueError("Документ не может быть источником собственного совпадения")
        if item.status != "processing":
            raise ValueError("Добавлять совпадения можно только во время анализа")
        match.check = item
        self.session.add(match)
        self.session.flush()
