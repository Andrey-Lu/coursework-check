from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Coursework, Document, DocumentCheck


class CatalogRepository:
    """Запросы для списка работ, версий и отчётов."""

    def __init__(self, session: Session):
        self.session = session

    def works(self):
        return list(self.session.scalars(select(Coursework).order_by(Coursework.id)))

    def document(self, key: int):
        return self.session.get(Document, key)

    def report(self, key: int):
        return self.session.get(DocumentCheck, key, options=[selectinload(DocumentCheck.matches)])
