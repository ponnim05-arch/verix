"""User-initiated erasure of whole documents (design 2026-12-14; ASSUMPTIONS A16).

Evidence rows are append-only for every other code path (TRD 12.3). Erasing a document is the one sanctioned exception: it removes the
document's rows together, as Core bulk statements that the per-row ORM guard does not intercept, and leaves a content-free tombstone.
One document at a time, each in its own transaction: lock the document row, re-check for a running job under the lock, remove the files,
then the rows. A job cannot start while the lock is held (on Postgres its insert waits on the row; on SQLite the writer is locked out), and
a document is never left listed without its file: files go first, and a storage failure keeps that document's rows so the user can retry.
"""
from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import delete, func, select, update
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


def _lock(db: Session, doc_id: str) -> bool:
    """Take the document row exclusively. False if it no longer exists (someone else erased it first)."""
    if db.execute(select(Document.id).where(Document.id == doc_id).with_for_update()).first() is None:
        return False
    db.execute(update(Document).where(Document.id == doc_id).values(status=Document.status))  # SQLite has no row locks: this takes its write lock
    return True


def _storage_error(done: int, total: int) -> ApiError:
    detail = "Try again to finish deleting this document." if total == 1 else f"{done} of {total} documents were deleted. Try again to finish."
    return ApiError(502, "storage_unavailable", f"The file store could not be reached. {detail}")


def _erase_one(db: Session, store: FileStore, doc_id: str) -> bool:
    """Erase one document in its own transaction. False if it was already gone; raises 409 if a job is running, StorageError if files fail."""
    if not _lock(db, doc_id):
        db.rollback()
        return False
    if _busy(db, [doc_id]):
        db.rollback()
        raise ApiError(409, "job_in_progress", "This document is still being processed. Wait for it to finish, then delete it.")
    try:
        store.delete_prefix(f"documents/{doc_id}/")
    except StorageError:
        db.rollback()
        raise
    fields = list(db.scalars(select(Field.id).where(Field.document_id == doc_id)))
    jobs = list(db.scalars(select(Job.id).where(Job.document_id == doc_id)))
    items = list(db.scalars(select(ReviewItem.id).where(ReviewItem.field_id.in_(fields)))) if fields else []
    n_cand = (db.scalar(select(func.count()).select_from(Candidate).where(Candidate.field_id.in_(fields))) or 0) if fields else 0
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
    db.commit()  # releases the lock
    return True


def delete_document(db: Session, store: FileStore, document_id: str) -> None:
    if db.get(Document, document_id) is None:
        raise NotFound("This document")
    try:
        gone = not _erase_one(db, store, document_id)
    except StorageError as exc:
        raise _storage_error(0, 1) from exc
    db.expire_all()
    if gone:
        raise NotFound("This document")


def delete_all(db: Session, store: FileStore) -> int:
    ids = list(db.scalars(select(Document.id)))
    if not ids:
        return 0
    if _busy(db):
        raise ApiError(409, "job_in_progress", "A document is still being processed. Wait for it to finish, then clear the history.")
    done = 0
    for doc_id in ids:
        try:
            done += _erase_one(db, store, doc_id)
        except StorageError as exc:
            raise _storage_error(done, len(ids)) from exc
        except ApiError as exc:
            if exc.status != 409:
                raise
            raise ApiError(409, "job_in_progress", f"A document started processing. {done} of {len(ids)} documents were deleted; wait for it to finish, then clear the rest.") from exc
    db.expire_all()
    return done
