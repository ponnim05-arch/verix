"""Writes the job's event log and stage rows. Each write commits on its own so readers see progress immediately."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from app.db.models import JobEvent, JobStage


def _now() -> datetime:
    return datetime.now(UTC)


class Emitter:
    def __init__(self, factory: sessionmaker[Session], document_id: str, job_id: str) -> None:
        self.factory, self.document_id, self.job_id = factory, document_id, job_id

    def emit(self, type_: str, *, stage: str | None = None, state: str | None = None, detail: str | None = None,
             data: dict[str, Any] | None = None) -> int:
        with self.factory() as s:
            ev = JobEvent(document_id=self.document_id, job_id=self.job_id, ts=_now(), type=type_, stage=stage, state=state, detail=detail, data=data)
            s.add(ev)
            s.commit()
            return ev.id

    def stage(self, stage: str, state: str, detail: str | None = None) -> None:
        """Stage transition: persisted as a job_stages row and as an event."""
        with self.factory() as s:
            row = s.query(JobStage).filter_by(job_id=self.job_id, stage=stage).order_by(JobStage.id.desc()).first()
            if state == "active" or row is None:
                row = JobStage(job_id=self.job_id, stage=stage, state=state, started_at=_now(), detail=detail)
                s.add(row)
            else:
                row.state, row.detail = state, detail
                if state in ("done", "failed", "skipped"):
                    row.ended_at = _now()
            s.commit()
        self.emit("stage_changed", stage=stage, state=state, detail=detail)
