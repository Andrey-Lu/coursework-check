from datetime import date

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.models import Review
from app.repositories.catalog_repository import CatalogRepository
from app.repositories.review_repository import ReviewRepository
from app.schemas.review import ReviewPut
from app.services.errors import Problem


class ReviewService:
    """Правила рассмотрения отчёта. У PUT и PATCH единая проверка итоговой записи."""

    def __init__(self, db: Session):
        self.db = db
        self.repo = ReviewRepository(db)
        self.catalog = CatalogRepository(db)

    def get(self, key):
        item = self.repo.get_by_id(key)
        if not item:
            raise Problem("Решение не найдено", 404)
        return item

    def list_for(self, teacher_id, coursework_id):
        return self.repo.get_all(teacher_id=teacher_id, coursework_id=coursework_id)

    def validate(self, data, check, teacher_id, day):
        work = check.document.coursework
        if teacher_id != work.teacher_id:
            raise Problem("Работа назначена другому преподавателю")
        if data.decision == "revise":
            if data.grade is not None or not data.due_date or data.due_date < day:
                raise Problem("Для доработки нужен срок не ранее дня решения и пустая оценка")
        else:
            if data.grade is None or data.due_date is not None:
                raise Problem("Для допуска нужна оценка и пустой срок")
            if check.text_similarity > work.threshold and not data.detailed_check:
                raise Problem("Превышен порог. Требуется детальное рассмотрение")

    def create(self, data):
        check = self.catalog.report(data.check_id)
        if not check:
            raise Problem("Отчёт не найден", 404)
        if check.status != "awaiting_review":
            raise Problem("Отчёт не готов либо решение уже принято", 409)
        today = date.today()
        self.validate(data, check, data.teacher_id, today)
        item = self.repo.add(Review(**data.model_dump(), review_date=today))
        self.db.commit()
        return item

    def replace(self, key, data):
        item = self.get(key)
        self.validate(data, item.check, item.teacher_id, item.review_date)
        item.duration_minutes = data.duration_minutes
        self.repo.update(item, **data.model_dump(exclude={"duration_minutes"}))
        self.db.commit()
        return item

    def patch(self, key, changes):
        item = self.get(key)
        delta = changes.model_dump(exclude_unset=True)
        if not delta:
            raise Problem("Передайте хотя бы одно изменение")
        values = {k: getattr(item, k) for k in ReviewPut.model_fields}
        try:
            merged = ReviewPut.model_validate(values | delta)
        except ValidationError as exc:
            raise Problem("Обязательное поле не может быть пустым") from exc
        return self.replace(key, merged)

    def delete(self, key):
        self.repo.delete(self.get(key))
        self.db.commit()
