"""Document routes (TRD Section 7)."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import load_yaml_config
from app.db.models import Document, Field, Job, Page
from app.deps import get_db, get_extractor, get_ocr, get_ocr_alt, get_provider, get_store
from app.errors import NotFound
from app.processing.extract import Extractor
from app.processing.ingest import inspect_upload
from app.processing.ocr_base import OCREngine
from app.providers.llm_base import LLMProvider
from app.schemas import contract as C
from app.services import results
from app.services.pipeline import get_limits, ingest_document
from app.services.process import process
from app.storage import FileStore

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
    ocr: Annotated[OCREngine, Depends(get_ocr)],
    ocr_alt: Annotated[OCREngine, Depends(get_ocr_alt)],
    extractor: Annotated[Extractor, Depends(get_extractor)],
    provider: Annotated[LLMProvider, Depends(get_provider)],
    files: Annotated[list[UploadFile], File()],
    category: Annotated[C.DocCategory | None, Form()] = None,
    auto_process: Annotated[bool, Form()] = True,
) -> list[C.DocumentSummary]:
    max_bytes, max_pages = get_limits()
    payload = [(f.filename or "document", await f.read()) for f in files]
    for _name, data in payload:  # reject the whole request before storing anything if any file is invalid
        inspect_upload(data, max_bytes=max_bytes, max_pages=max_pages)
    out: list[C.DocumentSummary] = []
    for name, data in payload:
        doc = ingest_document(db, store, data, name, category=category)
        if auto_process:
            process(db, store, doc.id, ocr=ocr, ocr_alt=ocr_alt, extractor=extractor, provider=provider)
        out.append(results.summarize(db, doc))
    return out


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
    return Response(store.get(page.image_path), media_type="image/png", headers={"Cache-Control": "private, max-age=3600"})


@router.post("/{document_id}/process", response_model=C.Job)
def process_document(
    document_id: str, db: Db,
    store: Annotated[FileStore, Depends(get_store)],
    ocr: Annotated[OCREngine, Depends(get_ocr)],
    ocr_alt: Annotated[OCREngine, Depends(get_ocr_alt)],
    extractor: Annotated[Extractor, Depends(get_extractor)],
    provider: Annotated[LLMProvider, Depends(get_provider)],
    body: C.ProcessRequest | None = None,
) -> C.Job:
    doc = _doc(db, document_id)
    system = (body.system if body and body.system else None) or str(load_yaml_config().get("healing", {}).get("system", "C"))
    job = Job(id="job_" + uuid.uuid4().hex[:8], document_id=doc.id, state="running", system=system, started_at=datetime.now(UTC))
    db.add(job)
    db.commit()
    try:
        process(db, store, doc.id, ocr=ocr, ocr_alt=ocr_alt, extractor=extractor, provider=provider)
        job.state = "completed"
    except Exception as exc:  # recorded, never swallowed silently
        job.state, job.error = "failed", f"{type(exc).__name__}: {exc}"
    job.ended_at = datetime.now(UTC)
    db.commit()
    return C.Job(id=job.id, document_id=doc.id, state=job.state, system=job.system,
                 started_at=results.iso(job.started_at), ended_at=results.iso(job.ended_at), error=job.error)


@router.get("/{document_id}/result", response_model=C.DocumentResult)
def get_result(document_id: str, db: Db) -> C.DocumentResult:
    return results.build_result(db, _doc(db, document_id))


@router.get("/{document_id}/recovery", response_model=C.RecoveryHistory)
def get_recovery(document_id: str, db: Db) -> C.RecoveryHistory:
    doc = _doc(db, document_id)
    unresolved = [C.UnresolvedEntry(field_key=f.key, reason=f.unresolved_reason or "", candidates=[])
                  for f in db.scalars(select(Field).where(Field.document_id == doc.id, Field.status == "unresolved"))]
    return C.RecoveryHistory(document_id=doc.id, attempts=[], unresolved=unresolved, errors_detected=0)
