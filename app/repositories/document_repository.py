from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Document


class DocumentRepository:
    """Версии одной работы упорядочены по номеру, а не по имени файла."""

    def __init__(self, session: Session):
        self.session = session

    def add(self, document: Document) -> Document:
        self.session.add(document)
        self.session.flush()
        return document

    def versions(self, work_id: int) -> list[Document]:
        query = select(Document).where(Document.coursework_id == work_id)
        return list(self.session.scalars(query.order_by(Document.version)))

    def by_key(self, storage_key: str) -> Document | None:
        return self.session.scalar(select(Document).where(Document.storage_key == storage_key))
