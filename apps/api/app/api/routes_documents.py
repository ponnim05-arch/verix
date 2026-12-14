"""Document routes (TRD Section 7)."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import load_yaml_config
from app.db.models import Document, Page
from app.deps import get_db, get_runner, get_store
from app.errors import ApiError, NotFound
from app.processing.ingest import inspect_upload
from app.schemas import contract as C
from app.services import erasure, results
from app.services.pipeline import get_limits, ingest_document
from app.storage import FileStore
from app.workflow.runner import JobConflictError, JobRunner, create_job

router = APIRouter(prefix="/documents", tags=["documents"])
Db = Annotated[Session, Depends(get_db)]


def _doc(db: Session, document_id: str) -> Document:
    doc = db.get(Document, document_id)
    if doc is None:
        raise NotFound("This document")
    return doc


@router.post("", response_model=list[C.DocumentSummary], status_code=201)
async def upload_documents(
    db: Db,
    store: Annotated[FileStore, Depends(get_store)],
    runner: Annotated[JobRunner, Depends(get_runner)],
    files: Annotated[list[UploadFile], File()],
    category: Annotated[C.DocCategory | None, Form()] = None,
    auto_process: Annotated[bool, Form()] = True,
) -> list[C.DocumentSummary]:
    max_bytes, max_pages = get_limits()
    payload = [(f.filename or "document", await f.read()) for f in files]
    for _name, data in payload:  # reject the whole request before storing anything if any file is invalid
        inspect_upload(data, max_bytes=max_bytes, max_pages=max_pages)
    docs = [ingest_document(db, store, data, name, category=category) for name, data in payload]
    jobs = [create_job(db, d.id, system=str(load_yaml_config().get("healing", {}).get("system", "C"))) for d in docs] if auto_process else []
    for j in jobs:
        runner.submit(j.id)  # returns at once; progress is read from the event stream
    db.expire_all()  # a runner that finished inline must not leave stale rows in this session
    return [results.summarize(db, d) for d in docs]


@router.get("", response_model=list[C.DocumentSummary])
def list_documents(
    db: Db,
    status: C.DocumentStatus | None = None,
    category: C.DocCategory | None = None,
    q: str | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[C.DocumentSummary]:
    stmt = select(Document).order_by(Document.uploaded_at.desc(), Document.id)
    if category:
        stmt = stmt.where(Document.category == category)
    if q:
        stmt = stmt.where(Document.filename.ilike(f"%{q}%"))
    summaries = [results.summarize(db, d) for d in db.scalars(stmt)]  # status is derived from fields, so filter after
    if status:
        summaries = [s for s in summaries if s.status == status]
    return summaries[offset:offset + limit]


@router.get("/{document_id}", response_model=C.DocumentSummary)
def get_document(document_id: str, db: Db) -> C.DocumentSummary:
    return results.summarize(db, _doc(db, document_id))


@router.patch("/{document_id}", response_model=C.DocumentSummary)
def patch_document(document_id: str, body: C.CategoryPatch, db: Db) -> C.DocumentSummary:
    doc = _doc(db, document_id)
    doc.category, doc.category_source = body.category, "user"
    db.commit()
    return results.summarize(db, doc)


@router.get("/{document_id}/pages/{page_no}/image", response_class=Response)
def page_image(document_id: str, page_no: int, db: Db, store: Annotated[FileStore, Depends(get_store)]) -> Response:
    page = db.scalar(select(Page).where(Page.document_id == document_id, Page.page_no == page_no))
    if page is None:
        raise NotFound("This page")
    try:
        data = store.get(page.image_path)
    except FileNotFoundError as exc:
        raise NotFound("This page") from exc
    return Response(data, media_type="image/png", headers={"Cache-Control": "private, max-age=3600"})


@router.post("/{document_id}/process", response_model=C.Job, status_code=202)
def process_document(document_id: str, db: Db, runner: Annotated[JobRunner, Depends(get_runner)], body: C.ProcessRequest | None = None) -> C.Job:
    doc = _doc(db, document_id)
    system = (body.system if body and body.system else None) or str(load_yaml_config().get("healing", {}).get("system", "C"))
    try:
        job = create_job(db, doc.id, system=system, config=(body.config_overrides if body and body.config_overrides else {}))
    except JobConflictError as exc:
        raise ApiError(409, "job_in_progress", "This document is already being processed.") from exc
    runner.submit(job.id)
    db.refresh(job)
    return C.Job(id=job.id, document_id=doc.id, state=job.state, system=job.system,
                 started_at=results.iso(job.started_at) if job.started_at else None,
                 ended_at=results.iso(job.ended_at) if job.ended_at else None, error=job.error)


@router.get("/{document_id}/result", response_model=C.DocumentResult)
def get_result(document_id: str, db: Db) -> C.DocumentResult:
    return results.build_result(db, _doc(db, document_id))


@router.get("/{document_id}/recovery", response_model=C.RecoveryHistory)
def get_recovery(document_id: str, db: Db) -> C.RecoveryHistory:
    return results.build_recovery(db, _doc(db, document_id))


def _attachment(filename: str) -> str:
    """Content-Disposition value: an ASCII fallback plus the exact UTF-8 name, with quotes and control characters removed."""
    clean = "".join(ch for ch in filename if ch.isprintable() and ch not in '"\\/')
    ascii_name = clean.encode("ascii", "replace").decode().replace("?", "_") or "document"
    return f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(clean or 'document')}"


@router.get("/{document_id}/file", response_class=Response)
def download_original(document_id: str, db: Db, store: Annotated[FileStore, Depends(get_store)]) -> Response:
    doc = _doc(db, document_id)
    try:
        data = store.get(doc.storage_path)
    except FileNotFoundError as exc:
        raise NotFound("The original file") from exc
    return Response(data, media_type=doc.mime, headers={"Content-Disposition": _attachment(doc.filename), "Cache-Control": "private, no-store"})


@router.get("/{document_id}/history.json", response_model=C.HistoryExport)
def export_history(document_id: str, db: Db) -> Response:
    doc = _doc(db, document_id)
    body = C.HistoryExport(exported_at=datetime.now(UTC).isoformat(), document=results.summarize(db, doc),
                           result=results.build_result(db, doc), recovery=results.build_recovery(db, doc))
    return Response(body.model_dump_json(), media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="{doc.id}-history.json"', "Cache-Control": "private, no-store"})


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: str, db: Db, store: Annotated[FileStore, Depends(get_store)]) -> Response:
    erasure.delete_document(db, store, document_id)
    return Response(status_code=204)


@router.delete("", response_model=C.DeleteAllResult)
def delete_all_documents(db: Db, store: Annotated[FileStore, Depends(get_store)]) -> C.DeleteAllResult:
    return C.DeleteAllResult(deleted=erasure.delete_all(db, store))
