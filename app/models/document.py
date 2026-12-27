from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Document(Base):
    """Метаданные одной версии. Время поступления хранится в UTC."""

    __tablename__ = "documents"
    __table_args__ = (
        UniqueConstraint("coursework_id", "version", name="uq_document_version"),
        CheckConstraint("version > 0 AND file_size > 0", name="ck_document_size_version"),
        CheckConstraint("file_format IN ('docx','pdf')", name="ck_document_format"),
        CheckConstraint("trim(file_name) <> '' AND trim(storage_key) <> ''", name="ck_names"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    coursework_id: Mapped[int] = mapped_column(ForeignKey("courseworks.id"))
    version: Mapped[int]
    file_name: Mapped[str]
    file_format: Mapped[str]
    file_size: Mapped[int]
    storage_key: Mapped[str] = mapped_column(unique=True)
    uploaded_at: Mapped[datetime] = mapped_column(server_default=func.current_timestamp())
    coursework: Mapped["Coursework"] = relationship(back_populates="documents")
    checks: Mapped[list["DocumentCheck"]] = relationship(back_populates="document", foreign_keys="DocumentCheck.document_id")

