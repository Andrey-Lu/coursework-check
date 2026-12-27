"""Локальное сравнение предложений. Показатель определён для пары документов."""
import io
import re
from collections import Counter
from math import sqrt
from zipfile import ZipFile

from defusedxml.ElementTree import fromstring
from pypdf import PdfReader

from app.services.errors import Problem

MAX_BYTES = 5 * 1024 * 1024
MIN_SCORE = 0.80


def extract(data: bytes, kind: str) -> list[tuple[str, str]]:
    """Извлекает предложения из основного текста DOCX или текстового слоя PDF."""
    if len(data) > MAX_BYTES:
        raise Problem("Размер файла превышает 5 МиБ", 413)
    try:
        if kind == "docx":
            with ZipFile(io.BytesIO(data)) as archive:
                if sum(x.file_size for x in archive.infolist()) > 20 * 1024 * 1024:
                    raise Problem("Слишком большой распакованный DOCX", 413)
                root = fromstring(archive.read("word/document.xml"))
                chunks = [(f"абзац {n}", "".join(t.text or "" for t in p.iterfind(".//{*}t")))
                          for n, p in enumerate(root.iterfind(".//{*}p"), 1)]
        elif kind == "pdf" and data.startswith(b"%PDF-"):
            pdf = PdfReader(io.BytesIO(data))
            if pdf.is_encrypted or len(pdf.pages) > 30:
                raise Problem("Нужен незашифрованный PDF объёмом до 30 страниц")
            chunks = [(f"страница {n}", p.extract_text(extraction_mode="layout") or "")
                      for n, p in enumerate(pdf.pages, 1)]
        else:
            raise Problem("Поддерживаются только DOCX и PDF с текстом", 415)
    except Problem:
        raise
    except Exception as exc:
        raise Problem("Не удалось прочитать документ. Проверьте формат и содержимое") from exc
    if sum(len(t) for _, t in chunks) > 100_000:
        raise Problem("В учебном режиме поддерживается до 100 000 символов", 413)
    result = []
    for location, chunk in chunks:
        parts = re.split(r"\n{2,}|(?<=[.!?])\s+", chunk)
        for i, part in enumerate(parts, 1):
            part = " ".join(part.split())
            if len(words(part)) >= 5:
                result.append((f"{location}, предложение {i}", part))
    if not result:
        raise Problem("Текст не найден. Нужно предложение минимум из пяти слов")
    if len(result) > 300:
        raise Problem("Слишком много предложений для учебного сравнения", 413)
    return result


def words(s):
    return re.findall(r"[^\W_]+", s.casefold().replace("ё", "е"))


def vector(s):
    counts = Counter(words(s))
    norm = sqrt(sum(n*n for n in counts.values()))
    return {word: n/norm for word, n in counts.items()}


def compare(target, source):
    """Доля предложений работы, имеющих хотя бы одно совпадение в источнике."""
    archive = [(where, text, vector(text)) for where, text in source]
    matches = []
    for where, text in target:
        v = vector(text)
        best = -1
        for position, quote, other in archive:
            similarity = sum(n*other.get(word, 0) for word, n in v.items())
            if similarity > best:
                best = similarity
                location, fragment = position, quote
        if best + 1e-12 >= MIN_SCORE:
            matches.append(dict(location=where, fragment=text, source_location=location,
                                source_fragment=fragment, match_type="text",
                                similarity=round(100*best, 2)))
    return round(100*len(matches)/len(target), 2), matches


