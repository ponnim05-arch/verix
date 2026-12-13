"""Demo-only routes (TRD Section 7). Behind `demo.enable_fault_injection` and a rate limit; never part of the evaluation path."""
from __future__ import annotations

import io
import time
from collections import deque
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import load_yaml_config
from app.db.models import Document
from app.deps import get_db, get_runner, get_store
from app.errors import ApiError, NotFound
from app.faults import FAULTS, apply_fault
from app.faults.sample import draw_invoice
from app.schemas import contract as C
from app.services import results
from app.services.pipeline import ingest_document, safe_filename
from app.storage import FileStore
from app.workflow.runner import JobRunner, create_job

router = APIRouter(prefix="/demo", tags=["demo"])
_recent: deque[float] = deque()


def _check_rate(limit: int) -> None:
    now = time.monotonic()
    while _recent and now - _recent[0] > 3600:
        _recent.popleft()
    if len(_recent) >= limit:
        raise ApiError(429, "rate_limited", "Too many demo requests. Try again later.")
    _recent.append(now)


@router.post("/inject-fault", response_model=C.DocumentSummary, status_code=201)
def inject_fault(body: C.DemoFaultRequest, db: Annotated[Session, Depends(get_db)], store: Annotated[FileStore, Depends(get_store)],
                 runner: Annotated[JobRunner, Depends(get_runner)]) -> C.DocumentSummary:
    cfg = load_yaml_config()
    demo = cfg.get("demo", {})
    if not demo.get("enable_fault_injection", False):
        raise ApiError(403, "demo_disabled", "Fault injection is turned off.")
    if body.fault != "rasterise_pdf" and body.fault not in FAULTS:
        raise ApiError(422, "unknown_fault", f"Unknown fault: {body.fault}.", {"faults": sorted([*FAULTS, "rasterise_pdf"])})
    _check_rate(int(demo.get("rate_limit_per_hour", 30)))

    if body.document_id:
        src = db.get(Document, body.document_id)
        if src is None:
            raise NotFound("This document")
        data, mime, stem, sample = store.get(src.storage_path), src.mime, src.filename.rsplit(".", 1)[0], src.is_sample
    else:  # a generated invoice, labelled as sample data
        buf = io.BytesIO()
        draw_invoice().save(buf, "PNG")
        data, mime, stem, sample = buf.getvalue(), "image/png", "sample_invoice", True
    try:
        out, out_mime, rec = apply_fault(data, mime, body.fault, seed=body.seed, severity=body.severity, params=body.params)
    except (ValueError, KeyError) as exc:
        raise ApiError(422, "fault_not_applicable", str(exc)) from exc
    doc = ingest_document(db, store, out, safe_filename(f"{stem}_{body.fault}.{'pdf' if out_mime == 'application/pdf' else 'png'}"))
    doc.is_sample, doc.injected_fault = sample, rec.as_dict()
    db.commit()
    job = create_job(db, doc.id, system=str(cfg.get("healing", {}).get("system", "C")))
    runner.submit(job.id)
    db.expire_all()
    return results.summarize(db, doc)

