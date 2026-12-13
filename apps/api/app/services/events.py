"""Read side of the job event log. The stream and the polling fallback return the same events."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Job, JobEvent
from app.schemas import contract as C
from app.services.results import iso

TERMINAL = ("job_finished", "job_failed")


def latest_job(session: Session, document_id: str) -> Job | None:
    return session.scalars(select(Job).where(Job.document_id == document_id).order_by(Job.started_at.desc().nullsfirst(), Job.id.desc())).first()


def read_events(session: Session, job_id: str, after: int = 0) -> list[C.ProcessingEvent]:
    rows = session.scalars(select(JobEvent).where(JobEvent.job_id == job_id, JobEvent.id > after).order_by(JobEvent.id))
    return [C.ProcessingEvent(seq=r.id, ts=iso(r.ts), document_id=r.document_id, type=r.type, stage=r.stage, state=r.state,
                              detail=r.detail, data=r.data) for r in rows]


def sse_frame(e: C.ProcessingEvent) -> str:
    return f"id: {e.seq}\ndata: {e.model_dump_json()}\n\n"
