from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Coursework(Base):
    __tablename__ = "courseworks"
    __table_args__ = (
        CheckConstraint("threshold BETWEEN 0 AND 100", name="ck_threshold"),
        CheckConstraint("trim(title) <> '' AND trim(discipline) <> ''", name="ck_title"),
        CheckConstraint("academic_year BETWEEN 2000 AND 2100", name="ck_year"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id"), index=True)
    title: Mapped[str]
    discipline: Mapped[str]
    academic_year: Mapped[int]  
    threshold: Mapped[int]  
    student: Mapped["Student"] = relationship(back_populates="works")
    teacher: Mapped["Teacher"] = relationship(back_populates="works")
    documents: Mapped[list["Document"]] = relationship(back_populates="coursework")
