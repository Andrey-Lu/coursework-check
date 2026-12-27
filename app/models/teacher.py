from sqlalchemy import CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Teacher(Base):
    __tablename__ = "teachers"
    __table_args__ = (
        CheckConstraint("trim(full_name) <> '' AND trim(department) <> ''",
                        name="ck_teacher_fields"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str]
    department: Mapped[str]
    works: Mapped[list["Coursework"]] = relationship(back_populates="teacher")
