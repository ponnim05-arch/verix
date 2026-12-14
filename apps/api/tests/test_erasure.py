"""Erasing a document removes its rows and files together and leaves a content-free tombstone (design 2026-12-14)."""
from __future__ import annotations

from pathlib import Path

import pytest
from fixtures_gen import draw_invoice, to_png
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import (
    AppendOnlyViolation,
    Base,
    Candidate,
    DeletionTombstone,
    Document,
    Failure,
    Field,
    Job,
    JobEvent,
    JobStage,
    Page,
    ProcessingRun,
    RecoveryAttempt,
    ReviewEvent,
    ReviewItem,
    ValidationResult,
)
from app.db.session import make_engine
from app.errors import ApiError, NotFound
from app.services import erasure
from app.services.pipeline import ingest_document
from app.storage import LocalFileStore, StorageError

CHILD_TABLES = (Page, Job, JobStage, JobEvent, ProcessingRun, Field, Candidate, ValidationResult, Failure, RecoveryAttempt, ReviewItem, ReviewEvent)


@pytest.fixture()
def env(tmp_path: Path) -> tuple[Session, LocalFileStore]:
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)(), LocalFileStore(tmp_path / "store")


def _make_doc(db: Session, store: LocalFileStore, job_state: str = "done") -> Document:
    """A document with one row in every child table, as a finished healing run leaves it."""
    doc = ingest_document(db, store, to_png(draw_invoice()), "inv.png")
    job = Job(id=f"job_{doc.id}", document_id=doc.id, state=job_state)
    db.add(job)
    db.flush()
    run = ProcessingRun(document_id=doc.id, stage="extract", tool="rules")
    fld = Field(id=f"{doc.id}:total", document_id=doc.id, key="total", label="Total", grp="header")
    db.add_all([run, fld, JobStage(job_id=job.id, stage="ocr", state="done"), JobEvent(document_id=doc.id, job_id=job.id, type="stage")])
    db.flush()
    cand = Candidate(field_id=fld.id, value_raw="100.00", origin="extract", run_id=run.id)
    db.add(cand)
    db.flush()
    failure = Failure(document_id=doc.id, field_id=fld.id, category="F1", detector="d")
    item = ReviewItem(id=f"rv_{doc.id}", field_id=fld.id, reason="check")
    db.add_all([failure, item, ValidationResult(field_id=fld.id, candidate_id=cand.id, validator="v", status="pass")])
    db.flush()
    db.add_all([RecoveryAttempt(id=f"ra_{doc.id}", failure_id=failure.id, field_id=fld.id, attempt_no=1, action="R1", outcome="ok"),
                ReviewEvent(review_item_id=item.id, decision="accept", reviewer="me")])
    db.commit()
    return doc


def _counts(db: Session, doc_id: str) -> dict[str, int]:
    return {m.__tablename__: db.scalar(select(func.count()).select_from(m)) or 0 for m in (Document, *CHILD_TABLES)}


def test_delete_removes_all_rows_and_files(env: tuple[Session, LocalFileStore]) -> None:
    db, store = env
    keep = _make_doc(db, store)
    gone = _make_doc(db, store)
    original, page = gone.storage_path, gone.pages[0].image_path
    erasure.delete_document(db, store, gone.id)
    assert db.get(Document, gone.id) is None
    assert not store.exists(original) and not store.exists(page)
    assert store.exists(keep.storage_path)
    after = _counts(db, gone.id)
    assert all(n == 1 for n in after.values()), after  # only the other document's single row per table is left


def test_delete_writes_tombstone_without_content(env: tuple[Session, LocalFileStore]) -> None:
    db, store = env
    doc = _make_doc(db, store)
    erasure.delete_document(db, store, doc.id)
    t = db.scalars(select(DeletionTombstone)).one()
    assert (t.document_id, t.fields, t.candidates) == (doc.id, 1, 1)
    assert {c.name for c in DeletionTombstone.__table__.columns} == {"id", "document_id", "deleted_at", "fields", "candidates"}


def test_delete_refuses_running_job(env: tuple[Session, LocalFileStore]) -> None:
    db, store = env
    doc = _make_doc(db, store, job_state="running")
    with pytest.raises(ApiError) as e:
        erasure.delete_document(db, store, doc.id)
    assert (e.value.status, e.value.code) == (409, "job_in_progress")
    assert db.get(Document, doc.id) is not None and store.exists(doc.storage_path)


def test_delete_missing_is_not_found(env: tuple[Session, LocalFileStore]) -> None:
    db, store = env
    with pytest.raises(NotFound):
        erasure.delete_document(db, store, "doc_nope")


def test_storage_failure_keeps_rows(env: tuple[Session, LocalFileStore]) -> None:
    db, store = env
    doc = _make_doc(db, store)

    class Broken(LocalFileStore):
        def delete_prefix(self, prefix: str) -> int:
            raise StorageError("boom")

    broken = Broken(store.root)
    with pytest.raises(ApiError) as e:
        erasure.delete_document(db, broken, doc.id)
    assert (e.value.status, e.value.code) == (502, "storage_unavailable")
    assert db.get(Document, doc.id) is not None and db.scalars(select(DeletionTombstone)).first() is None


def test_delete_all_counts_and_refuses_when_running(env: tuple[Session, LocalFileStore]) -> None:
    db, store = env
    assert erasure.delete_all(db, store) == 0
    _make_doc(db, store)
    busy = _make_doc(db, store, job_state="queued")
    with pytest.raises(ApiError) as e:
        erasure.delete_all(db, store)
    assert e.value.status == 409 and db.scalar(select(func.count()).select_from(Document)) == 2
    db.execute(Job.__table__.update().where(Job.document_id == busy.id).values(state="done"))
    db.commit()
    assert erasure.delete_all(db, store) == 2
    assert db.scalar(select(func.count()).select_from(Document)) == 0


def test_append_only_guard_still_blocks_orm_delete(env: tuple[Session, LocalFileStore]) -> None:
    db, store = env
    _make_doc(db, store)
    cand = db.scalars(select(Candidate)).one()
    db.delete(cand)
    with pytest.raises(AppendOnlyViolation):
        db.commit()
