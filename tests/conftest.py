from datetime import date, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session

from app.db.engine import make_engine
from app.models import Review
from app.repositories.document_repository import DocumentRepository
from examples.seed import DEMO_KEY, seed


@pytest.fixture
def database(tmp_path):
    """Тесты применяют миграцию к собственному файлу, рабочая БД не открывается."""
    engine = make_engine(tmp_path / "test.db")
    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    cfg.attributes["test_engine"] = engine
    try:
        command.upgrade(cfg, "head")
        yield engine, cfg
    finally:
        engine.dispose()


@pytest.fixture
def db(database):
    with Session(database[0]) as session:
        seed(session)
        session.commit()
        yield session


@pytest.fixture
def ready(db):
    return DocumentRepository(db).by_key(DEMO_KEY).checks[0]


@pytest.fixture
def decision(ready):
    return Review(check_id=ready.id, teacher_id=ready.document.coursework.teacher_id,
                  review_date=date.today(), duration_minutes=25, detailed_check=False,
                  decision="revise", due_date=date.today()+timedelta(days=5),
                  feedback="Нужна ссылка на источник")
