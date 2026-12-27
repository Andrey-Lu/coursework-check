from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Coursework, Document, DocumentCheck, Review


class ReviewRepository:
    """Решения преподавателя. Фиксацией транзакции управляет вызывающий код."""

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, review_id: int) -> Review | None:
        return self.session.get(Review, review_id)

    def for_check(self, check_id: int) -> Review | None:
        return self.session.scalar(select(Review).where(Review.check_id == check_id))

    def get_all(self, *, teacher_id: int | None = None,
                coursework_id: int | None = None) -> list[Review]:
        query = select(Review)
        if teacher_id is not None:
            query = query.where(Review.teacher_id == teacher_id)
        if coursework_id is not None:
            query = query.join(Review.check).join(DocumentCheck.document).where(
                Document.coursework_id == coursework_id)
        return list(self.session.scalars(query.order_by(Review.id)))

    def add(self, review: Review) -> Review:
        """Сохраняет решение только после получения отчёта."""
        check = self.session.get(DocumentCheck, review.check_id)
        if check is None or check.status != "awaiting_review":
            raise ValueError("Нужен готовый отчёт без принятого решения")
        work = check.document.coursework
        self._validate(work, check, review.teacher_id, review.decision, review.detailed_check)
        review.check = check
        check.status = "completed"
        self.session.add(review)
        self.session.flush()
        return review

    @staticmethod
    def _validate(work: Coursework, check: DocumentCheck, teacher_id: int,
                  decision: str, detailed_check: bool) -> None:
        if work.teacher_id != teacher_id:
            raise ValueError("Работа назначена другому преподавателю")
        if decision == "admit" and check.text_similarity > work.threshold and not detailed_check:
            raise ValueError("При превышении порога требуется детальное рассмотрение")

    def update(self, review: Review, *, decision: str, grade: int | None,
               due_date: date | None, feedback: str, detailed_check: bool) -> None:
        """Исправляет решение, сохраняя исходные измерения анализа и автора."""
        check = review.check
        self._validate(check.document.coursework, check, review.teacher_id,
                       decision, detailed_check)
        review.decision = decision
        review.grade = grade
        review.due_date = due_date
        review.feedback = feedback
        review.detailed_check = detailed_check
        self.session.flush()

    def delete(self, review: Review) -> None:
        """Удаляет решение, возвращая отчёт в очередь рассмотрения."""
        check = review.check
        check.status = "awaiting_review"
        self.session.delete(review)
        self.session.flush()
        self.session.expire(check, ["review"])
