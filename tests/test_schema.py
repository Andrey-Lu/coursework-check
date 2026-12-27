from alembic import command
from sqlalchemy import inspect, text

from app.db.base import Base


def test_seven_tables_and_foreign_keys(database):
    engine, _ = database
    schema = inspect(engine)
    assert set(schema.get_table_names()) == set(Base.metadata.tables) | {"alembic_version"}
    assert len(Base.metadata.tables) == 7
    assert {fk["referred_table"] for fk in schema.get_foreign_keys("reviews")} == {
        "document_checks", "teachers"}
    with engine.connect() as conn:
        assert conn.scalar(text("PRAGMA foreign_keys")) == 1
        assert conn.scalar(text("PRAGMA integrity_check")) == "ok"


def test_repeated_upgrade_and_metadata(database):
    _, cfg = database
    command.upgrade(cfg, "head")
    command.check(cfg)


def test_downgrade_and_restore(database):
    engine, cfg = database
    command.downgrade(cfg, "base")
    assert set(inspect(engine).get_table_names()) <= {"alembic_version"}
    command.upgrade(cfg, "head")
    command.check(cfg)
