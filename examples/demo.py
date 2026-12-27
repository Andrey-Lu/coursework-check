"""Каждая команда открывает отдельную транзакцию. Использовать на учебной базе."""
import argparse
from datetime import date, timedelta

from sqlalchemy import func, select, text

from app.db.base import Base
from app.db.engine import DB_PATH
from app.db.session import SessionLocal
from app.models import Review
from app.repositories.check_repository import CheckRepository
from app.repositories.coursework_repository import CourseworkRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.review_repository import ReviewRepository
from examples.seed import DEMO_KEY

INITIAL = "Демо: уточнить ссылку в главе 2."
CORRECTED = "Демо: источник указан, цитата проверена."


def run(session, action):
    docs = DocumentRepository(session)
    checks = CheckRepository(session)
    repo = ReviewRepository(session)
    if action == "audit":
        print("База:", DB_PATH)
        for table in Base.metadata.sorted_tables:
            print(f"{table.name:20} {session.scalar(select(func.count()).select_from(table))}")
        print("Проверка внешних ключей включена:", session.scalar(text("PRAGMA foreign_keys")))
        print("Нарушения связей:", session.execute(text("PRAGMA foreign_key_check")).all())
        print("Целостность:", session.scalar(text("PRAGMA integrity_check")))
        return

    doc = docs.by_key(DEMO_KEY)
    if doc is None:
        raise ValueError("Сначала выполните python -m examples.seed")
    work = doc.coursework
    check = checks.history(doc.id)[-1]
    result = repo.for_check(check.id)
    if action == "versions":
        print(work.title, "|", work.student.code, "|", work.teacher.full_name)
        for version in docs.versions(work.id):
            for item in checks.history(version.id):
                print("Версия", version.version, "|", version.file_name, "|", item.status,
                      "| решение:", item.review.decision if item.review else "ожидается")
        print("Текстовое сходство:", check.text_similarity, "% | порог:", work.threshold, "%")
        print("Структурное:", check.structural_similarity, "% | семантическое:",
              check.semantic_similarity if check.semantic_similarity is not None else "нет измерения")
        for match in check.matches:
            print(match.location, "|", match.fragment)
            print("Источник:", match.source.file_name, "|", match.source_location,
                  "|", match.source_fragment, "| сходство фрагментов:", match.similarity, "%")
        return
    if action == "teacher":
        items = CourseworkRepository(session).for_teacher(work.teacher_id)
        print("Преподаватель:", work.teacher.full_name)
        for obj in items:
            print(obj.id, obj.title, "|", obj.discipline)
        print("Работ:", len(items), "| решений:", len(repo.get_all(teacher_id=work.teacher_id)))
        return
    if action == "retry":
        failed = docs.by_key("demo/09/v1.pdf")
        attempt = checks.start(failed.id)
        if attempt.status == "processing":
            checks.finish(attempt, 17)
        for item in checks.history(failed.id):
            print("Попытка", item.id, "|", item.status, "|", item.error_message or "Отчёт получен")
        return
    if action == "create":
        if result:
            raise ValueError("Решение уже существует. Выполните read")
        result = repo.add(Review(check_id=check.id, teacher_id=work.teacher_id,
                                 review_date=date.today(), duration_minutes=25,
                                 decision="revise", detailed_check=False, grade=None,
                                 due_date=date.today()+timedelta(days=7), feedback=INITIAL))
    if action in ("update", "delete"):
        if not result or result.feedback not in (INITIAL, CORRECTED):
            raise ValueError("Изменять можно только демонстрационное решение")
        if action == "update":
            repo.update(result, decision="admit", grade=4, due_date=None,
                        feedback=CORRECTED, detailed_check=True)
        else:
            repo.delete(result)
            result = None
    print(action.upper(), "|", work.title, "| версия", doc.version, "|", check.status)
    if result:
        print("Решение №", result.id, result.decision, "| оценка:", result.grade,
              "| срок:", result.due_date, "| детально:", result.detailed_check)
        print(result.feedback)
    else:
        print("Решения для этой проверки нет. Отчёт и документ сохранены.")
    print("Решений по работе:", len(repo.get_all(coursework_id=work.id)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices="audit versions teacher create read update delete retry".split())
    try:
        with SessionLocal.begin() as db:
            run(db, parser.parse_args().action)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
