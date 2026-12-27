from datetime import date, datetime

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Review(Base):
    """Итог рассмотрения отчёта. Дата решения задаётся по местному календарю."""

    __tablename__ = "reviews"
    __table_args__ = (
        CheckConstraint("length(trim(feedback)) BETWEEN 1 AND 1000", name="ck_feedback"),
        CheckConstraint("duration_minutes BETWEEN 1 AND 1440", name="ck_duration"),
        CheckConstraint("(decision = 'admit' AND grade IS NOT NULL AND grade BETWEEN 3 AND 5 "
                        "AND due_date IS NULL) OR (decision = 'revise' AND grade IS NULL "
                        "AND due_date IS NOT NULL AND due_date >= review_date)", name="ck_decision"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    check_id: Mapped[int] = mapped_column(ForeignKey("document_checks.id"), unique=True)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id"))
    review_date: Mapped[date]
    reviewed_at: Mapped[datetime] = mapped_column(server_default=func.current_timestamp())
    duration_minutes: Mapped[int]
    decision: Mapped[str]
    detailed_check: Mapped[bool] = mapped_column(Boolean(create_constraint=True, name="ck_detail"))
    grade: Mapped[int | None]
    due_date: Mapped[date | None]
    feedback: Mapped[str]
    check: Mapped["DocumentCheck"] = relationship(back_populates="review")
    teacher: Mapped["Teacher"] = relationship()
