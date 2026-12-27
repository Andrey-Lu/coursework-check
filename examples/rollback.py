"""Проверка настоящего отката в отдельной транзакции без изменения журнала."""
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.session import SessionLocal
from app.models import Student


def main():
    code = "TEMP-" + uuid4().hex
    try:
        with SessionLocal.begin() as session:
            for n in (1, 2):
                session.add(Student(code=code, full_name=f"Пример {n}", group_name="Тест"))
                session.flush()
                print("Первая вставка прошла, транзакция ещё не подтверждена.")
    except IntegrityError as exc:
        if "students.code" not in str(exc.orig):
            raise
        print("Вторая вставка отклонена:", exc.orig)
    else:
        raise RuntimeError("Нарушение уникальности не обнаружено")
    with SessionLocal() as session:
        found = session.scalar(select(Student).where(Student.code == code))
        if found is not None:
            raise RuntimeError("Откат не выполнен")
        print("После rollback первая запись отсутствует. Проверено в новой сессии.")


if __name__ == "__main__":
    main()
