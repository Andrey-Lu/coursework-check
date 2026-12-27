from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Coursework


class CourseworkRepository:
    """Работы, назначенные преподавателю."""

    def __init__(self, session: Session):
        self.session = session

    def get(self, work_id: int) -> Coursework | None:
        return self.session.get(Coursework, work_id)

    def for_teacher(self, teacher_id: int) -> list[Coursework]:
        query = select(Coursework).where(Coursework.teacher_id == teacher_id)
        return list(self.session.scalars(query.order_by(Coursework.id)))
