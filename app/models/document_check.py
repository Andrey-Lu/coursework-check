from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class DocumentCheck(Base):
    """Одна попытка анализа. Неизмеренный показатель хранится как NULL."""

    __tablename__ = "document_checks"
    __table_args__ = (
        Index("uq_open_check", "document_id", unique=True,
              sqlite_where=text("status IN ('pending','processing','awaiting_review')")),
        CheckConstraint("status IN ('pending','processing','awaiting_review','completed',"
                        "'processing_error','check_error')", name="ck_status"),
        CheckConstraint("(status IN ('processing_error','check_error') AND "
                        "length(trim(coalesce(error_message,''))) > 0) OR "
                        "(status NOT IN ('processing_error','check_error') AND "
                        "error_message IS NULL)", name="ck_error"),
        CheckConstraint("status NOT IN ('awaiting_review','completed') OR "
                        "(text_similarity IS NOT NULL AND completed_at IS NOT NULL)",
                        name="ck_report"),
        CheckConstraint("completed_at IS NULL OR (started_at IS NOT NULL AND "
                        "completed_at >= started_at)", name="ck_check_dates"),
        CheckConstraint("text_similarity BETWEEN 0 AND 100", name="ck_text"),
        CheckConstraint("structural_similarity BETWEEN 0 AND 100", name="ck_structure"),
        CheckConstraint("semantic_similarity BETWEEN 0 AND 100", name="ck_semantic"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"), index=True)
    source_document_id: Mapped[int | None] = mapped_column(ForeignKey("documents.id"))
    status: Mapped[str] = mapped_column(default="pending")
    text_similarity: Mapped[float | None]
    structural_similarity: Mapped[float | None]
    semantic_similarity: Mapped[float | None]
    started_at: Mapped[datetime | None]
    completed_at: Mapped[datetime | None]
    error_message: Mapped[str | None]
    document: Mapped["Document"] = relationship(back_populates="checks", foreign_keys=[document_id])
    matches: Mapped[list["Match"]] = relationship(back_populates="check")
    review: Mapped["Review | None"] = relationship(back_populates="check")

