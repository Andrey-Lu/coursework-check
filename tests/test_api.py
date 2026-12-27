from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.dependencies import get_session, get_storage
from app.main import app
from app.services.comparison import MAX_BYTES, compare, extract, words
from examples.seed import seed

SAMPLES = Path(__file__).resolve().parents[1] / "sample_documents"


@pytest.fixture
def client(database, tmp_path):
    engine, _ = database
    with Session(engine) as db:
        seed(db)
        db.commit()

    def tx():
        with Session(engine, expire_on_commit=False) as session:
            yield session

    app.dependency_overrides[get_session] = tx
    app.dependency_overrides[get_storage] = lambda: tmp_path / "uploads"
    try:
        with TestClient(app) as c:
            yield c
    finally:
        app.dependency_overrides.clear()


def upload(c, name, work, data=None):
    if data is None:
        data = (SAMPLES / name).read_bytes()
    return c.post("/documents", files={"file": (name, data)},
                  data={"coursework_id": work, "version": 2})


@pytest.fixture
def pair(client):
    source = upload(client, "archive.pdf", 2)
    target = upload(client, "work.docx", 4)
    assert source.status_code == target.status_code == 201
    return {"source_document_id": source.json()["id"], "document_id": target.json()["id"]}


@pytest.fixture
def report(client, pair):
    res = client.post("/checks", json=pair)
    assert res.status_code == 201
    return res.json()


def revise(report):
    return dict(check_id=report["id"], teacher_id=2, decision="revise", detailed_check=False,
                grade=None, due_date=str(date.today()+timedelta(days=7)),
                feedback="Уточнить ссылки", duration_minutes=25)


admit = dict(decision="admit", detailed_check=True, grade=4, due_date=None,
             feedback="Цитирование подтверждено", duration_minutes=27)


def test_analysis(client, pair, report):
    assert len(client.get("/courseworks").json()) == 10
    assert len(client.get("/courseworks?teacher_id=2").json()) == 5
    assert len(client.get("/courseworks/4/documents").json()) == 2
    assert report["status"] == "awaiting_review"
    assert report["text_similarity"] == 50 and report["semantic_similarity"] is None
    assert len(report["matches"]) == 2
    assert report["matches"][0]["source_location"].startswith("страница 1")
    assert report["matches"][0]["similarity"] == 100
    again = client.post("/checks", json=pair)
    assert again.status_code == 200 and again.json() == report
    assert client.get(f"/checks/{report['id']}").json() == report
    assert upload(client, "work.docx", 4).status_code == 409
    assert client.post("/checks", json=pair | {"source_document_id": 1}).status_code == 409


def test_decision_lifecycle(client, report):
    res = client.post("/reviews", json=revise(report))
    assert res.status_code == 201
    url = f"/reviews/{res.json()['id']}"
    assert client.post("/reviews", json=revise(report)).status_code == 409
    assert client.get(url).json() == res.json()
    assert res.json() in client.get("/reviews?coursework_id=4&teacher_id=2").json()
    changed = client.put(url, json=admit)
    assert changed.status_code == 200 and changed.json() == res.json() | admit
    assert client.put(url, json=admit).json() == changed.json()
    patch = {"feedback": "Подтверждено"}
    assert client.patch(url, json=patch).json() == changed.json() | patch
    assert client.get(f"/checks/{report['id']}").json()["status"] == "completed"
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    assert client.get(f"/checks/{report['id']}").json() == report


@pytest.mark.parametrize("method,delta", [
    ("put", {"decision": "admit"}), ("put", admit | {"detailed_check": False}),
    ("put", admit | {"due_date": "2030-01-01"}), ("put", admit | {"grade": None}),
    ("patch", {"decision": "admit"}), ("patch", {"feedback": None}),
    ("patch", {"duration_minutes": 0}), ("patch", {"teacher_id": 1}),
    ("patch", {"grade": 3}), ("patch", {"due_date": None}),
    ("patch", {"feedback": "  "}), ("patch", {"grade": 6}), ("patch", {})
])
def test_rejected_update_preserves_row(client, report, method, delta):
    body = revise(report)
    before = client.post("/reviews", json=body)
    assert before.status_code == 201
    url = f"/reviews/{before.json()['id']}"
    assert client.request(method, url, json=delta).status_code == 422
    assert client.get(url).json() == before.json()


@pytest.mark.parametrize("change,status", [
    ({"teacher_id": 1}, 422), ({"due_date": "2000-01-01"}, 422),
    ({"check_id": 9999}, 404), ({"check_id": 10}, 409)
])
def test_bad_create(client, change, status):
    assert client.post("/reviews", json=revise({"id": 8}) | change).status_code == status


@pytest.mark.parametrize("name,data,status", [
    ("a.docx", b"broken", 422), ("a.pdf", b"plain", 415),
    ("a.txt", b"test", 415), pytest.param("a.pdf", b"x"*(MAX_BYTES+1), 413, id="too-large")
])
def test_reject_file(client, name, data, status):
    assert upload(client, name, 4, data).status_code == status
    assert len(client.get("/courseworks/4/documents").json()) == 1


def test_not_found_and_same_work(client):
    assert client.get("/courseworks/9999/documents").status_code == 404
    assert client.get("/checks/9999").status_code == 404
    for target, source, status in [(1, 1, 422), (1, 11, 422), (99, 2, 404)]:
        assert client.post("/checks", json=dict(document_id=target,
                           source_document_id=source)).status_code == status


def test_retry_when_original_restored(client, pair, tmp_path):
    original = next((tmp_path / "uploads").glob("*.pdf"))
    original.unlink()
    first = client.post("/checks", json=pair).json()
    assert first["status"] == "check_error" and first["error_message"]
    original.write_bytes((SAMPLES / "archive.pdf").read_bytes())
    second = client.post("/checks", json=pair).json()
    assert second["id"] != first["id"] and second["text_similarity"] == 50
    assert client.get(f"/checks/{first['id']}").json() == first


def test_similarity_is_counted_once():
    assert words("Ёж. ЁЖ!") == ["еж", "еж"]
    part = ("A", "Раз два три четыре пять")
    other = ("B", "Шесть семь восемь девять десять")
    assert compare([part], [other]) == (0, [])
    assert compare([part], [part, part])[0] == 100
    assert compare([part], [("C", "Раз два три четыре десять")])[0] == 100
    assert len(extract((SAMPLES / "archive.pdf").read_bytes(), "pdf")) == 4


