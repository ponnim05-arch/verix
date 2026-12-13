"""Overview, review, reports, events, lineage, demo (contract stubs until implemented)."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas import contract as C

router = APIRouter()


def _todo() -> HTTPException:
    return HTTPException(status_code=501, detail="Not implemented yet")


@router.get("/overview", response_model=C.OverviewMetrics, tags=["overview"])
def overview() -> C.OverviewMetrics:
    raise _todo()


@router.get("/documents/{document_id}/events", response_model=list[C.ProcessingEvent], tags=["events"],
            description="Server-Sent Events stream of ProcessingEvent objects (text/event-stream).")
def events(document_id: str) -> list[C.ProcessingEvent]:
    raise _todo()


@router.get("/fields/{field_id}/lineage", response_model=C.ExtractedField, tags=["fields"])
def lineage(field_id: str) -> C.ExtractedField:
    raise _todo()


@router.get("/review", response_model=list[C.ReviewItem], tags=["review"])
def review_queue() -> list[C.ReviewItem]:
    raise _todo()


@router.post("/review/{item_id}/decision", response_model=C.ReviewEvent, tags=["review"])
def review_decision(item_id: str, body: C.ReviewDecisionRequest) -> C.ReviewEvent:
    raise _todo()


@router.get("/reports", response_model=list[C.ReportRow], tags=["reports"])
def reports_index() -> list[C.ReportRow]:
    raise _todo()


@router.get("/reports/{document_id}.json", response_model=C.DocumentResult, tags=["reports"])
def report_json(document_id: str) -> C.DocumentResult:
    raise _todo()
