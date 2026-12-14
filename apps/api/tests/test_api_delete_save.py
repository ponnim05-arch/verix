"""Delete, original download and history export through the real routes (design 2026-12-14)."""
from __future__ import annotations

import io
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from fixtures_gen import draw_invoice, to_png
from sqlalchemy.orm import Session, sessionmaker

from app import deps
from app.db.models import Base, Document, Job
from app.db.session import make_engine
from app.main import create_app
from app.storage import LocalFileStore
from app.workflow.runner import JobRunner


class _NoopRunner(JobRunner):
    """Accepts jobs and never runs them, so a document can be uploaded without OCR and a job can be left running."""

    def __init__(self) -> None:  # no workflow deps needed
        self.pool = None

    def submit(self, job_id: str) -> None:
        return None


@pytest.fixture()
def env(tmp_path: Path) -> Iterator[tuple[TestClient, sessionmaker[Session], LocalFileStore]]:
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    store = LocalFileStore(tmp_path / "store")
    app = create_app()
    app.dependency_overrides[deps.get_factory] = lambda: factory
    app.dependency_overrides[deps.get_store] = lambda: store
    app.dependency_overrides[deps.get_runner] = lambda: _NoopRunner()
    with TestClient(app) as c:
        yield c, factory, store


def _upload(c: TestClient, name: str = "inv.png") -> tuple[str, bytes]:
    data = to_png(draw_invoice())
    r = c.post("/api/v1/documents", files=[("files", (name, io.BytesIO(data), "image/png"))], data={"auto_process": "false"})
    assert r.status_code == 201, r.text
    return r.json()[0]["id"], data


def _set_job(factory: sessionmaker[Session], doc_id: str, state: str) -> None:
    with factory() as s:
        s.add(Job(id=f"job_{doc_id}", document_id=doc_id, state=state))
        s.commit()


def test_delete_document_then_404(env: tuple[TestClient, sessionmaker[Session], LocalFileStore]) -> None:
    c, _, _ = env
    doc_id, _data = _upload(c)
    assert c.delete(f"/api/v1/documents/{doc_id}").status_code == 204
    assert c.get(f"/api/v1/documents/{doc_id}").status_code == 404
    assert c.get("/api/v1/documents").json() == []
    assert c.delete(f"/api/v1/documents/{doc_id}").status_code == 404  # a second delete is a clean 404, not an error


def test_delete_running_returns_409(env: tuple[TestClient, sessionmaker[Session], LocalFileStore]) -> None:
    c, factory, _ = env
    doc_id, _ = _upload(c)
    _set_job(factory, doc_id, "running")
    r = c.delete(f"/api/v1/documents/{doc_id}")
    assert r.status_code == 409 and r.json()["error"]["code"] == "job_in_progress"
    assert c.get(f"/api/v1/documents/{doc_id}").status_code == 200


def test_download_original_matches_upload_bytes(env: tuple[TestClient, sessionmaker[Session], LocalFileStore]) -> None:
    c, _, _ = env
    doc_id, data = _upload(c, "my invoice.png")
    r = c.get(f"/api/v1/documents/{doc_id}/file")
    assert r.status_code == 200 and r.content == data
    assert r.headers["content-type"] == "image/png"
    assert 'filename="my invoice.png"' in r.headers["content-disposition"] and r.headers["content-disposition"].startswith("attachment")


def test_download_missing_file_404(env: tuple[TestClient, sessionmaker[Session], LocalFileStore]) -> None:
    c, _, store = env
    doc_id, _ = _upload(c)
    store.delete_prefix(f"documents/{doc_id}/")  # the row survives but its file is gone
    r = c.get(f"/api/v1/documents/{doc_id}/file")
    assert r.status_code == 404 and "traceback" not in r.text.lower()


def test_history_export_has_document_result_recovery(env: tuple[TestClient, sessionmaker[Session], LocalFileStore]) -> None:
    c, _, _ = env
    doc_id, _ = _upload(c)
    r = c.get(f"/api/v1/documents/{doc_id}/history.json")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"exported_at", "document", "result", "recovery"}
    assert body["document"]["id"] == doc_id and body["result"]["document"]["id"] == doc_id
    assert r.headers["content-disposition"] == f'attachment; filename="{doc_id}-history.json"'


def test_clear_all_returns_count(env: tuple[TestClient, sessionmaker[Session], LocalFileStore]) -> None:
    c, _, _ = env
    _upload(c, "a.png")
    _upload(c, "b.png")
    r = c.delete("/api/v1/documents")
    assert r.status_code == 200 and r.json() == {"deleted": 2}
    assert c.get("/api/v1/documents").json() == []


def test_clear_all_empty_returns_zero(env: tuple[TestClient, sessionmaker[Session], LocalFileStore]) -> None:
    c, _, _ = env
    assert c.delete("/api/v1/documents").json() == {"deleted": 0}


def test_download_filename_cannot_break_the_header(env: tuple[TestClient, sessionmaker[Session], LocalFileStore]) -> None:
    c, factory, _ = env
    doc_id, _ = _upload(c)
    with factory() as s:  # a stored name with a quote, a newline and a non-ASCII letter
        s.get(Document, doc_id).filename = 'a"b\né.png'  # type: ignore[union-attr]
        s.commit()
    cd = c.get(f"/api/v1/documents/{doc_id}/file").headers["content-disposition"]
    assert cd.startswith('attachment; filename="ab_.png"') and "filename*=UTF-8''ab%C3%A9.png" in cd


def test_page_image_with_missing_file_is_a_clean_404(env: tuple[TestClient, sessionmaker[Session], LocalFileStore]) -> None:
    c, _, store = env
    doc_id, _ = _upload(c)
    store.delete_prefix(f"documents/{doc_id}/")
    r = c.get(f"/api/v1/documents/{doc_id}/pages/1/image")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"
