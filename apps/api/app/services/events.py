"""Processing events derived from what was actually persisted (no scripted or invented events).

P3-P4 covers upload, classification, text recognition and extraction. Later stages are reported as skipped
until the verification gate and recovery agent exist (P5-P7), which will append their own events.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Candidate, Document, Field, ProcessingRun
from app.schemas import contract as C
from app.services.results import counts_for, iso

STAGE_OF_RUN = {"classification": "classification", "ocr": "ocr", "extraction": "extraction"}
LABEL = {"classification": "Classified", "ocr": "Text recognised", "extraction": "Fields extracted"}
ACTIVE = {"classification": "Reading layout and keywords", "ocr": "Recognising text", "extraction": "Extracting fields"}
LATER: list[tuple[C.Stage, str]] = [("error_detection", "Checks arrive with verification"), ("recovery", "Recovery arrives with the agent"),
                                    ("source_verification", "Source checks arrive with verification")]


def events_for(session: Session, doc: Document) -> list[C.ProcessingEvent]:
    runs = session.scalars(select(ProcessingRun).where(ProcessingRun.document_id == doc.id).order_by(ProcessingRun.id)).all()
    ev: list[tuple[str, int, C.ProcessingEvent]] = []

    def add(ts: object, order: int, **kw: object) -> None:
        ev.append((iso(ts), order, C.ProcessingEvent(ts=iso(ts), document_id=doc.id, **kw)))

    add(doc.uploaded_at, 0, type="job_started", detail="Job started")
    add(doc.uploaded_at, 1, type="stage_changed", stage="uploaded", state="done", detail="Document uploaded")
    seen: set[str] = set()
    for r in runs:
        stage = STAGE_OF_RUN.get(r.stage)
        if not stage or stage in seen:
            continue
        seen.add(stage)
        add(r.started_at, 2, type="stage_changed", stage=stage, state="active", detail=ACTIVE[stage])
        end = r.ended_at or r.started_at
        if stage == "classification":
            add(end, 3, type="stage_changed", stage=stage, state="done", detail=doc.category.capitalize())
        else:
            add(end, 3, type="stage_changed", stage=stage, state="done" if r.status == "ok" else "failed", detail=LABEL[stage])
        if stage == "extraction":
            for f, cand in session.execute(select(Field, Candidate).join(Candidate, Candidate.id == Field.current_candidate_id)
                                        .where(Field.document_id == doc.id, Field.row_no.is_(None)).order_by(Candidate.id)):
                if cand.bbox:
                    add(end, 4, type="field_extracted", stage="extraction", detail=f.label,
                        data={"key": f.key, "bbox": cand.bbox, "page_no": cand.page_no or 1})
    if "extraction" in seen:
        for stage, detail in LATER:
            add(doc.uploaded_at if not runs else runs[-1].ended_at or runs[-1].started_at, 5, type="stage_changed", stage=stage, state="skipped", detail=detail)
        c = counts_for(session, doc.id)
        add(runs[-1].ended_at or runs[-1].started_at, 6, type="job_finished",
            detail=f"{c.fields} fields extracted, none verified yet",
            data={"counts": {"verified": c.verified, "recovered": c.recovered, "needs_review": c.needs_review + c.unverified + c.unresolved}})
    ev.sort(key=lambda t: (t[0], t[1]))
    return [e for _, _, e in ev]
