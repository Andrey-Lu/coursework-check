"""Вымышленные данные. Сохраняются метаданные файлов и учебные результаты анализа."""
from datetime import date, timedelta

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import Student, Teacher, Coursework, Document, Match, Review
from app.repositories.check_repository import CheckRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.review_repository import ReviewRepository

TITLES = [
    "Электронный каталог библиотеки", "Расписание занятий", "Складской учёт",
    "Сервис бронирования аудиторий", "Мониторинг успеваемости", "Архив проектов",
    "Планирование практики", "Учёт оборудования", "Цифровая кафедра", "База публикаций",
]
DEMO_KEY = "demo/01/v2.docx"


def seed(session):
    """Повторный запуск в этой базе не добавляет дубликатов."""
    docs = DocumentRepository(session)
    if docs.by_key(DEMO_KEY):
        return False
    if session.scalar(select(Student.id).limit(1)) is not None:
        raise ValueError("Для подготовки примера нужна пустая учебная база")
    teachers = [Teacher(full_name=name, department="Информационные технологии")
                for name in ("Ирина Лескова", "Олег Речной")]
    students = [Student(code=f"S{i:02}", full_name=f"Студент {i:02}",
                        group_name=f"ПИ-{1 + i % 2}") for i in range(1, 6)]
    db_checks = CheckRepository(session)
    reviews = ReviewRepository(session)
    for i, title in enumerate(TITLES, 1):
        work = Coursework(student=students[(i-1) % 5], teacher=teachers[(i-1) % 2],
                          title=title, discipline="Базы данных" if i <= 5 else "Программирование",
                          academic_year=2026, threshold=30)
        session.add(work)
        session.flush()
        doc = docs.add(Document(coursework_id=work.id, version=1, file_name=f"work_{i}.pdf",
                                file_format="pdf", storage_key=f"demo/{i:02}/v1.pdf",
                                file_size=45000+i*1500))
        check = db_checks.start(doc.id)
        if i == 9:
            db_checks.fail(check, "Учебный пример недоступности сервиса")
            continue
        if i == 10:
            continue
        db_checks.finish(check, 41 if i == 1 else 10+i)
        if i <= 6:
            revise = i == 1
            reviews.add(Review(check_id=check.id, teacher_id=work.teacher_id,
                               review_date=date.today(), duration_minutes=12+i,
                               decision="revise" if revise else "admit", detailed_check=revise,
                               grade=None if revise else 4,
                               due_date=date.today()+timedelta(days=7) if revise else None,
                               feedback="Уточнить ссылки." if revise else "Допущена к защите."))
    first = docs.by_key("demo/01/v1.pdf")
    doc = docs.add(Document(coursework_id=first.coursework_id, version=2,
                            file_name="catalogue_v2.docx", file_format="docx",
                            storage_key=DEMO_KEY, file_size=61200))
    check = db_checks.start(doc.id)
    db_checks.add_match(check, Match(source_document_id=docs.by_key("demo/06/v1.pdf").id,
                        match_type="text", similarity=87, fragment="Поиск по названию книги",
                        source_fragment="Поиск по названию издания",
                        location="Глава 2, абзац 4", source_location="Глава 3, абзац 2"))
    db_checks.finish(check, 38, structural=24)
    return True


if __name__ == "__main__":
    with SessionLocal.begin() as session:
        created = seed(session)
    print("Учебные записи сохранены." if created else "Набор уже загружен, изменений нет.")
