import os
from pathlib import Path

from sqlalchemy import URL, create_engine, event

DEFAULT_DB = Path(__file__).resolve().parents[2] / "coursework.db"
DB_PATH = Path(os.getenv("COURSEWORK_DB", str(DEFAULT_DB))).resolve()


def make_engine(path: Path):
    """Открывает SQLite с проверкой внешних ключей для каждого соединения."""
    db = create_engine(URL.create("sqlite", database=str(path)),
                       connect_args={"autocommit": False})

    @event.listens_for(db, "connect")
    def enable_keys(connection, _):
        connection.autocommit = True
        connection.execute("PRAGMA foreign_keys=ON")
        connection.autocommit = False

    return db


engine = make_engine(DB_PATH)
