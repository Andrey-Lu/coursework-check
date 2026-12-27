from pathlib import Path
from uuid import uuid4

from sqlalchemy.orm import Session

from app.models import Document, Match
from app.repositories.catalog_repository import CatalogRepository
from app.repositories.check_repository import CheckRepository
from app.repositories.coursework_repository import CourseworkRepository
from app.repositories.document_repository import DocumentRepository
from app.services.comparison import compare, extract
from app.services.errors import Problem


class AnalysisService:
    def __init__(self, db: Session, storage: Path):
        self.db = db
        self.storage = storage
        self.catalog = CatalogRepository(db)
        self.works = CourseworkRepository(db)
        self.docs = DocumentRepository(db)
        self.checks = CheckRepository(db)

    def list_works(self, teacher_id):
        return self.catalog.works() if teacher_id is None else self.works.for_teacher(teacher_id)

    def versions(self, work_id):
        if not self.works.get(work_id):
            raise Problem("Работа не найдена", 404)
        return self.docs.versions(work_id)

    def upload(self, work_id, version, name, data):
        versions = self.versions(work_id)
        if any(doc.version == version for doc in versions):
            raise Problem("Эта версия уже зарегистрирована", 409)
        kind = Path(name).suffix.lower().lstrip(".")
        extract(data, kind)
        key = f"{uuid4().hex}.{kind}"
        self.storage.mkdir(parents=True, exist_ok=True)
        path = self.storage / key
        try:
            path.write_bytes(data)
            row = self.docs.add(Document(coursework_id=work_id, version=version,
                                         file_name=Path(name).name, file_format=kind,
                                         file_size=len(data), storage_key=key))
            self.db.commit()
            return row
        except Exception:
            path.unlink(missing_ok=True)
            raise

    def _read(self, document):
        # Имена, присланные клиентом, не используются в пути хранения.
        path = (self.storage / document.storage_key).resolve()
        if path.parent != self.storage.resolve() or not path.is_file():
            raise Problem("Оригинал отсутствует. Загрузите файл через API", 409)
        return extract(path.read_bytes(), document.file_format)

    def report(self, check_id):
        item = self.catalog.report(check_id)
        if not item:
            raise Problem("Проверка не найдена", 404)
        return item

    def run(self, data):
        target = self.catalog.document(data.document_id)
        source = self.catalog.document(data.source_document_id)
        if not target or not source:
            raise Problem("Документ или источник не найден", 404)
        if target.coursework_id == source.coursework_id:
            raise Problem("Выберите источник из другой курсовой работы")
        history = self.checks.history(target.id)
        if history and history[-1].status not in ("check_error", "processing_error"):
            if history[-1].source_document_id == source.id:
                return history[-1], False
            raise Problem("Для версии уже зарегистрирована проверка", 409)
        check = self.checks.start(target.id)
        check.source_document_id = source.id
        try:
            score, fragments = compare(self._read(target), self._read(source))
        except (Problem, OSError) as exc:
            self.checks.fail(check, str(exc) if isinstance(exc, Problem) else "Ошибка чтения файла")
        else:
            for fragment in fragments:
                self.checks.add_match(check, Match(source_document_id=source.id, **fragment))
            self.checks.finish(check, score)
        self.db.commit()
        return check, True
