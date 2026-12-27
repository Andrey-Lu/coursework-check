from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Match(Base):
    """Пара фрагментов с указанием источника и положения в обоих документах."""

    __tablename__ = "matches"
    __table_args__ = (
        CheckConstraint("match_type IN ('text','structural','semantic')", name="ck_match_type"),
        CheckConstraint("similarity BETWEEN 0 AND 100", name="ck_match_score"),
        CheckConstraint("trim(fragment) <> '' AND trim(source_fragment) <> '' AND "
                        "trim(location) <> '' AND trim(source_location) <> ''", name="ck_fragments"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    check_id: Mapped[int] = mapped_column(ForeignKey("document_checks.id"), index=True)
    source_document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"))
    match_type: Mapped[str]
    similarity: Mapped[float]
    fragment: Mapped[str]
    source_fragment: Mapped[str]
    location: Mapped[str]
    source_location: Mapped[str]
    check: Mapped["DocumentCheck"] = relationship(back_populates="matches")
    source: Mapped["Document"] = relationship()
