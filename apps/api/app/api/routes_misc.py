"""Overview, review, reports, events, lineage (TRD Section 7). Review and events are completed in P6-P7."""
from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.config import load_yaml_config
from app.db.models import Document, Field, RecoveryAttempt
from app.deps import get_db, get_factory
from app.errors import NotFound
from app.schemas import contract as C
from app.services import results
from app.services.events import TERMINAL, latest_job, read_events, sse_frame

router = APIRouter()
Db = Annotated[Session, Depends(get_db)]


def _todo() -> HTTPException:
    return HTTPException(status_code=501, detail="Not implemented yet")


@router.get("/overview", response_model=C.OverviewMetrics, tags=["overview"])
def overview(db: Db) -> C.OverviewMetrics:
    docs = [results.summarize(db, d) for d in db.scalars(select(Document).order_by(Document.uploaded_at.desc(), Document.id))]
    verified = sum(1 for d in docs if d.status == "verified" and d.counts.recovered == 0)
    recovered = sum(1 for d in docs if d.status == "verified" and d.counts.recovered > 0)
    attempts = db.scalar(select(func.count()).select_from(RecoveryAttempt)) or 0
    ok = db.scalar(select(func.count()).select_from(RecoveryAttempt).where(RecoveryAttempt.outcome == "succeeded")) or 0
    return C.OverviewMetrics(
        totals=C.OverviewTotals(processed=len(docs), verified=verified, recovered=recovered, needs_review=len(docs) - verified - recovered),
        recovery=C.OverviewRecovery(attempts=attempts, succeeded=ok, failed=attempts - ok), recent=docs[:8],
        is_sample=bool(docs) and all(d.is_sample for d in docs))


@router.get("/documents/{document_id}/events", response_model=list[C.ProcessingEvent], tags=["events"],
            description="Server-Sent Events stream of ProcessingEvent objects (text/event-stream) for the document's latest job, with heartbeats; "
                        "resumes from `Last-Event-ID`. Send `Accept: application/json` (and `?after=<seq>`) for the same events as a JSON array: "
                        "the polling fallback. 204 when the document has no job.")
async def events(document_id: str, request: Request, factory: Annotated[sessionmaker[Session], Depends(get_factory)], after: int = 0) -> Response:
    with factory() as s:
        if s.get(Document, document_id) is None:
            raise NotFound("This document")
        job = latest_job(s, document_id)
        job_id = job.id if job else None
        if job_id and "application/json" in request.headers.get("accept", "") and "text/event-stream" not in request.headers.get("accept", ""):
            return JSONResponse([e.model_dump(mode="json") for e in read_events(s, job_id, after)])
    if job_id is None:
        return Response(status_code=204)  # EventSource stops retrying on 204
    cursor = int(request.headers.get("last-event-id") or after or 0)
    cfg = load_yaml_config().get("sse", {})
    poll, beat, cap = float(cfg.get("poll_interval_s", 0.25)), float(cfg.get("heartbeat_s", 15)), float(cfg.get("max_stream_s", 900))

    async def stream() -> AsyncIterator[str]:
        nonlocal cursor
        started = last_sent = time.monotonic()
        yield "retry: 2000\n\n"
        while time.monotonic() - started < cap:
            if await request.is_disconnected():
                return
            with factory() as s:
                batch = read_events(s, job_id, cursor)
            for e in batch:
                cursor = e.seq or cursor
                last_sent = time.monotonic()
                yield sse_frame(e)
                if e.type in TERMINAL:
                    return
            if time.monotonic() - last_sent >= beat:
                last_sent = time.monotonic()
                yield "event: heartbeat\ndata: {}\n\n"
            await asyncio.sleep(poll)

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.get("/fields/{field_id}/lineage", response_model=C.ExtractedField, tags=["fields"])
def lineage(field_id: str, db: Db) -> C.ExtractedField:
    f = db.get(Field, field_id)
    if f is None:
        raise NotFound("This field")
    return results._field(db, f)


@router.get("/review", response_model=list[C.ReviewItem], tags=["review"])
def review_queue(db: Db) -> list[C.ReviewItem]:
    return results.review_items(db)


@router.post("/review/{item_id}/decision", response_model=C.ReviewEvent, tags=["review"])
def review_decision(item_id: str, body: C.ReviewDecisionRequest) -> C.ReviewEvent:
    raise _todo()


@router.get("/reports", response_model=list[C.ReportRow], tags=["reports"])
def reports_index(db: Db) -> list[C.ReportRow]:
    now = results.iso(datetime.now(UTC))
    return [C.ReportRow(document=d, generated_at=now, unresolved=d.counts.unresolved + d.counts.needs_review + d.counts.unverified)
            for d in (results.summarize(db, x) for x in db.scalars(select(Document).order_by(Document.uploaded_at.desc())))]


@router.get("/reports/{document_id}.json", response_model=C.DocumentResult, tags=["reports"])
def report_json(document_id: str, db: Db) -> C.DocumentResult:
    doc = db.get(Document, document_id)
    if doc is None:
        raise NotFound("This document")
    return results.build_result(db, doc)
