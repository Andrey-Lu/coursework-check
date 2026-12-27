from datetime import date, timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.models import Document, DocumentCheck, Student, Teacher, Review, Match
from app.repositories.coursework_repository import CourseworkRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.review_repository import ReviewRepository
from app.repositories.check_repository import CheckRepository
from examples.seed import seed


def test_seed_is_repeatable(db):
    assert not seed(db)
    for model, count in [(Student, 5), (Teacher, 2), (Document, 11), (Review, 6)]:
        assert db.scalar(select(func.count()).select_from(model)) == count


def test_versions_and_match_source(db, ready):
    docs = DocumentRepository(db).versions(ready.document.coursework_id)
    assert [doc.version for doc in docs] == [1, 2]
    assert docs[0].checks[0].review.decision == "revise"
    assert ready.review is None and ready.semantic_similarity is None
    assert ready.matches[0].source.storage_key == "demo/06/v1.pdf"


def test_teacher_filter(db, ready):
    teacher = ready.document.coursework.teacher_id
    works = CourseworkRepository(db).for_teacher(teacher)
    assert len(works) == 5 and all(x.teacher_id == teacher for x in works)
    rows = ReviewRepository(db).get_all(teacher_id=teacher)
    assert len(rows) == 3 and all(r.teacher_id == teacher for r in rows)


def test_crud_preserves_history(db, ready, decision):
    repo = ReviewRepository(db)
    key = repo.add(decision).id
    db.commit()
    assert repo.get_by_id(key).decision == "revise"
    assert ready.status == "completed"
    repo.update(decision, decision="admit", grade=4, due_date=None,
                feedback="Цитата оформлена", detailed_check=True)
    db.commit()
    assert repo.for_check(ready.id).grade == 4
    assert ready.text_similarity == 38
    assert len(repo.get_all(coursework_id=ready.document.coursework_id)) == 2
    repo.delete(decision)
    db.commit()
    assert repo.get_by_id(key) is None
    assert ready.review is None and ready.status == "awaiting_review"
    assert len(ready.matches) == 1
    assert len(repo.get_all(coursework_id=ready.document.coursework_id)) == 1


def test_missing_review(db):
    assert ReviewRepository(db).get_by_id(9999) is None


def test_repeat_request_returns_same_attempt(db):
    doc = DocumentRepository(db).by_key("demo/10/v1.pdf")
    repo = CheckRepository(db)
    assert repo.start(doc.id).id == repo.start(doc.id).id
    assert len(repo.history(doc.id)) == 1


def test_retry_retains_error(db):
    doc = DocumentRepository(db).by_key("demo/09/v1.pdf")
    repo = CheckRepository(db)
    next_check = repo.start(doc.id)
    repo.finish(next_check, 0)
    db.commit()
    old, new = repo.history(doc.id)
    assert old.status == "check_error" and old.error_message
    assert new.status == "awaiting_review" and new.text_similarity == 0


def test_duplicate_open_check_blocked_by_database(db, ready):
    db.add(DocumentCheck(document_id=ready.document_id))
    with pytest.raises(IntegrityError, match="UNIQUE"):
        db.flush()


def test_no_decision_during_processing(db, decision):
    decision.check_id = DocumentRepository(db).by_key("demo/10/v1.pdf").checks[0].id
    with pytest.raises(ValueError, match="отчёт"):
        ReviewRepository(db).add(decision)


def test_other_teacher_rejected(db, decision):
    decision.teacher_id = 2
    with pytest.raises(ValueError, match="преподавателю"):
        ReviewRepository(db).add(decision)


def test_no_second_decision(db, decision):
    repo = ReviewRepository(db)
    repo.add(decision)
    with pytest.raises(ValueError, match="отчёт"):
        repo.add(Review(check_id=decision.check_id))


@pytest.mark.parametrize("value", [0, 30, 30.1, 100])
def test_threshold(db, ready, decision, value):
    ready.text_similarity = value
    decision.decision, decision.grade, decision.due_date = "admit", 4, None
    repo = ReviewRepository(db)
    if value > 30:
        with pytest.raises(ValueError, match="порога"):
            repo.add(decision)
        decision.detailed_check = True
    assert repo.add(decision).id


def test_self_match(db):
    doc = DocumentRepository(db).by_key("demo/10/v1.pdf")
    with pytest.raises(ValueError, match="собственного"):
        CheckRepository(db).add_match(doc.checks[0], Match(source_document_id=doc.id))


def test_rollback_removes_both_inserts(db):
    for code in ("TEMP", "S01"):
        db.add(Student(code=code, full_name="Тест", group_name="А"))
        if code == "TEMP":
            db.flush()
    with pytest.raises(IntegrityError, match="students.code"):
        db.commit()
    db.rollback()
    assert db.scalar(select(Student).where(Student.code == "TEMP")) is None


@pytest.mark.parametrize("field,value", [
    ("version", 0), ("version", 1), ("file_format", "exe"),
    ("file_size", -1), ("coursework_id", 99999)
])
def test_invalid_document(db, ready, field, value):
    data = dict(coursework_id=ready.document.coursework_id, version=3, file_format="pdf",
                file_size=500, storage_key="tmp", file_name="test.pdf")
    data[field] = value
    with pytest.raises(IntegrityError):
        DocumentRepository(db).add(Document(**data))


@pytest.mark.parametrize("field,value", [
    ("text_similarity", -1), ("semantic_similarity", 101),
    ("structural_similarity", -0.5), ("status", "unknown")
])
def test_invalid_check(db, ready, field, value):
    setattr(ready, field, value)
    with pytest.raises(IntegrityError):
        db.flush()


@pytest.mark.parametrize("field,value", [
    ("duration_minutes", 0), ("feedback", "  "), ("feedback", "x"*1001),
    ("decision", "other"), ("due_date", None), ("grade", 3),
    ("due_date", date.today()-timedelta(days=1))
])
def test_bad_decision_rolls_back(db, ready, decision, field, value):
    setattr(decision, field, value)
    with pytest.raises(IntegrityError):
        ReviewRepository(db).add(decision)
    db.rollback()
    assert ready.status == "awaiting_review" and ready.review is None


@pytest.mark.parametrize("grade", [None, 2, 6])
def test_invalid_admission_grade(db, decision, grade):
    decision.decision, decision.grade, decision.due_date = "admit", grade, None
    decision.detailed_check = True
    with pytest.raises(IntegrityError, match="ck_decision"):
        ReviewRepository(db).add(decision)
