from sqlalchemy import CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (
        CheckConstraint("trim(code) <> '' AND trim(full_name) <> '' AND trim(group_name) <> ''",
                        name="ck_student_fields"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(unique=True)
    full_name: Mapped[str]
    group_name: Mapped[str]
    works: Mapped[list["Coursework"]] = relationship(back_populates="student")
