"""Creates and runs jobs. A job is one pass of the workflow over one document; its progress is the persisted event log."""
from __future__ import annotations

import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Document, Job, JobEvent
from app.errors import NotFound
from app.workflow.emitter import Emitter
from app.workflow.graph import WorkflowDeps, build_graph

ACTIVE = ("queued", "running")


class JobConflictError(Exception):
    """A job is already queued or running for this document."""


def _now() -> datetime:
    return datetime.now(UTC)


def create_job(session: Session, document_id: str, system: str = "C", config: dict[str, Any] | None = None) -> Job:
    if session.get(Document, document_id) is None:
        raise NotFound("This document")
    if session.scalar(select(Job.id).where(Job.document_id == document_id, Job.state.in_(ACTIVE)).limit(1)):
        raise JobConflictError(document_id)
    job = Job(id="job_" + uuid.uuid4().hex[:8], document_id=document_id, state="queued", system=system, config=config or {})
    session.add(job)
    try:
        session.commit()
    except IntegrityError as exc:  # the document was erased between the check above and this insert
        session.rollback()
        raise NotFound("This document") from exc
    return job


def fail_orphaned_jobs(session: Session) -> int:
    """After a restart no worker owns a queued/running job: mark it failed, and say so in its event log."""
    n = 0
    for job in session.scalars(select(Job).where(Job.state.in_(ACTIVE))):
        job.state, job.ended_at, job.error = "failed", _now(), "Interrupted by a restart."
        session.add(JobEvent(document_id=job.document_id, job_id=job.id, ts=_now(), type="job_failed", detail="Processing was interrupted. Process the document again."))
        n += 1
    session.commit()
    return n


class JobRunner:
    def __init__(self, deps: WorkflowDeps, *, inline: bool = False, workers: int = 2) -> None:
        self.deps, self.inline = deps, inline
        self.graph = build_graph(deps)
        self.pool = None if inline else ThreadPoolExecutor(max_workers=workers, thread_name_prefix="verix-job")

    def submit(self, job_id: str) -> None:
        if self.pool is None:
            self.run(job_id)
        else:
            self.pool.submit(self.run, job_id)

    def run(self, job_id: str) -> None:
        with self.deps.factory() as s:
            job = s.get(Job, job_id)
            if job is None:
                return
            job.state, job.started_at = "running", _now()
            doc_id, system = job.document_id, job.system
            s.commit()
        em = Emitter(self.deps.factory, doc_id, job_id)
        em.emit("job_started", detail="Job started")
        error: str | None = None
        try:
            out = self.graph.invoke({"document_id": doc_id, "job_id": job_id, "system": system,
                                     "deadline": time.monotonic() + self.deps.timeout_s})
            error = out.get("error")
        except Exception as exc:  # the graph itself failed: still end the stream with a terminal event
            error = f"{type(exc).__name__}: {exc}"
            em.emit("job_failed", detail="Processing failed.")
        with self.deps.factory() as s:
            job = s.get(Job, job_id)
            if job is not None:
                job.state, job.ended_at, job.error = ("failed" if error else "completed"), _now(), error
                s.commit()

    def shutdown(self) -> None:
        if self.pool is not None:
            self.pool.shutdown(wait=True, cancel_futures=False)
