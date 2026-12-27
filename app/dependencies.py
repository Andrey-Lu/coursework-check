import os
from pathlib import Path

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.engine import DB_PATH
from app.db.session import SessionLocal
from app.services.analysis_service import AnalysisService
from app.services.review_service import ReviewService


def get_session():
    with SessionLocal() as db:
        try:
            yield db
        except Exception:
            db.rollback()
            raise


def get_storage():
    return Path(os.getenv("COURSEWORK_UPLOADS", str(DB_PATH.parent / "uploads")))


def analysis_service(db: Session = Depends(get_session), path: Path = Depends(get_storage)):
    return AnalysisService(db, path)


def review_service(db: Session = Depends(get_session)):
    return ReviewService(db)
