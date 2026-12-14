"""User-initiated erasure of whole documents (design 2026-12-14; ASSUMPTIONS A16).

Evidence rows are append-only for every other code path (TRD 12.3). Erasing a document is the one sanctioned exception: it removes the
document's rows together, as Core bulk statements that the per-row ORM guard does not intercept, and leaves a content-free tombstone.
Files go first: if storage fails nothing in the database has changed, so the user can retry.
"""
from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.db.models import (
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
from app.errors import ApiError, NotFound
from app.storage import FileStore, StorageError
from app.workflow.runner import ACTIVE


def _busy(db: Session, document_ids: list[str] | None = None) -> bool:
    q = select(Job.id).where(Job.state.in_(ACTIVE))
    if document_ids is not None:
        q = q.where(Job.document_id.in_(document_ids))
    return db.scalar(q.limit(1)) is not None


def _erase(db: Session, store: FileStore, doc_ids: list[str]) -> None:
    try:
        for doc_id in doc_ids:
            store.delete_prefix(f"documents/{doc_id}/")
    except StorageError as exc:
        raise ApiError(502, "storage_unavailable", "The file store could not be reached, so nothing was deleted. Try again.") from exc
    for doc_id in doc_ids:
        fields = list(db.scalars(select(Field.id).where(Field.document_id == doc_id)))
        jobs = list(db.scalars(select(Job.id).where(Job.document_id == doc_id)))
        items = list(db.scalars(select(ReviewItem.id).where(ReviewItem.field_id.in_(fields)))) if fields else []
        n_cand = db.scalar(select(func.count()).select_from(Candidate).where(Candidate.field_id.in_(fields))) or 0 if fields else 0
        if items:
            db.execute(delete(ReviewEvent).where(ReviewEvent.review_item_id.in_(items)))
        if fields:
            db.execute(delete(ReviewItem).where(ReviewItem.field_id.in_(fields)))
            db.execute(delete(RecoveryAttempt).where(RecoveryAttempt.field_id.in_(fields)))
            db.execute(delete(ValidationResult).where(ValidationResult.field_id.in_(fields)))
        db.execute(delete(Failure).where(Failure.document_id == doc_id))
        if fields:
            db.execute(delete(Candidate).where(Candidate.field_id.in_(fields)))
        db.execute(delete(Field).where(Field.document_id == doc_id))
        db.execute(delete(JobEvent).where(JobEvent.document_id == doc_id))
        if jobs:
            db.execute(delete(JobStage).where(JobStage.job_id.in_(jobs)))
        db.execute(delete(Job).where(Job.document_id == doc_id))
        db.execute(delete(ProcessingRun).where(ProcessingRun.document_id == doc_id))
        db.execute(delete(Page).where(Page.document_id == doc_id))
        db.execute(delete(Document).where(Document.id == doc_id))
        db.add(DeletionTombstone(document_id=doc_id, deleted_at=datetime.now(UTC), fields=len(fields), candidates=n_cand))
    db.commit()


def delete_document(db: Session, store: FileStore, document_id: str) -> None:
    if db.get(Document, document_id) is None:
        raise NotFound("This document")
    if _busy(db, [document_id]):
        raise ApiError(409, "job_in_progress", "This document is still being processed. Wait for it to finish, then delete it.")
    _erase(db, store, [document_id])
    db.expire_all()


def delete_all(db: Session, store: FileStore) -> int:
    ids = list(db.scalars(select(Document.id)))
    if not ids:
        return 0
    if _busy(db):
        raise ApiError(409, "job_in_progress", "A document is still being processed. Wait for it to finish, then clear the history.")
    _erase(db, store, ids)
    db.expire_all()
    return len(ids)
