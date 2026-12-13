"""Read side: build contract objects from rows. Nothing is computed that is not stored (FR-NI)."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Candidate, Document, Field, RecoveryAttempt, ReviewEvent, ReviewItem
from app.schemas import contract as C


def iso(dt: object) -> str:
    return dt.isoformat().replace("+00:00", "Z") if hasattr(dt, "isoformat") else str(dt)


def image_url(doc_id: str, page_no: int) -> str:
    return f"/api/v1/documents/{doc_id}/pages/{page_no}/image"


def document_status(counts: C.FieldCounts) -> C.DocumentStatus:
    """Document status follows its fields: verified only when every field is verified or recovered."""
    if counts.fields == 0:
        return "needs_review"
    ok = counts.verified + counts.recovered
    if ok == counts.fields:
        return "verified"
    if ok > 0:
        return "partially_verified"
    return "needs_review"


def counts_for(session: Session, doc_id: str) -> C.FieldCounts:
    rows = dict(session.execute(select(Field.status, func.count()).where(Field.document_id == doc_id).group_by(Field.status)).all())
    total = sum(rows.values())
    return C.FieldCounts(fields=total, verified=rows.get("verified", 0), recovered=rows.get("recovered", 0),
                         needs_review=rows.get("needs_review", 0), unresolved=rows.get("unresolved", 0), unverified=rows.get("unverified", 0))


def summarize(session: Session, doc: Document) -> C.DocumentSummary:
    counts = counts_for(session, doc.id)
    attempts = session.scalar(select(func.count()).select_from(RecoveryAttempt).join(Field, Field.id == RecoveryAttempt.field_id)
                              .where(Field.document_id == doc.id)) or 0
    return C.DocumentSummary(id=doc.id, filename=doc.filename, category=doc.category, category_source=doc.category_source,
                             status=document_status(counts), page_count=doc.page_count, uploaded_at=iso(doc.uploaded_at), counts=counts,
                             attempts_total=attempts, is_sample=doc.is_sample)


def _field(session: Session, f: Field) -> C.ExtractedField:
    cands = session.scalars(select(Candidate).where(Candidate.field_id == f.id).order_by(Candidate.id)).all()
    cur = next((c for c in cands if c.id == f.current_candidate_id), None)
    attempts = session.scalars(select(RecoveryAttempt.id).where(RecoveryAttempt.field_id == f.id).order_by(RecoveryAttempt.attempt_no)).all()
    review = session.execute(select(ReviewEvent).join(ReviewItem, ReviewItem.id == ReviewEvent.review_item_id)
                             .where(ReviewItem.field_id == f.id).order_by(ReviewEvent.id.desc())).scalars().first()
    source = None
    if cur and cur.page_no is not None:
        source = C.Source(page_no=cur.page_no, bbox=cur.bbox, method=cur.method, tool_version=cur.tool_version)
    return C.ExtractedField(
        id=f.id, key=f.key, label=f.label, group=f.grp, value_raw=cur.value_raw if cur else None, value_norm=cur.value_norm if cur else None,
        status=f.status,
        heuristic_confidence=cur.heuristic_confidence if cur else None, source=source, validators=[],
        candidates=[C.Candidate(value_raw=c.value_raw, origin=c.origin, accepted=(c.id == f.current_candidate_id) if f.status in ("verified", "recovered") else None,
                                rejected_reason=c.rejected_reason) for c in cands],
        attempt_ids=list(attempts), unresolved_reason=f.unresolved_reason,
        review=C.ReviewInfo(decision=review.decision, reviewer=review.reviewer, corrected_value=review.corrected_value,
                            created_at=iso(review.created_at)) if review else None)


def build_result(session: Session, doc: Document) -> C.DocumentResult:
    fields = session.scalars(select(Field).where(Field.document_id == doc.id).order_by(Field.row_no.is_not(None), Field.row_no, Field.id)).all()
    header = [f for f in fields if f.row_no is None]
    order = {k: i for i, k in enumerate(["vendor", "customer_name", "customer_gstin", "invoice_number", "invoice_date", "currency",
                                         "subtotal", "tax", "discount", "total"])}
    header.sort(key=lambda f: order.get(f.key, 99))
    rows: dict[int, dict[str, C.ExtractedField]] = {}
    for f in fields:
        if f.row_no is not None:
            rows.setdefault(f.row_no, {})[f.key] = _field(session, f)
    return C.DocumentResult(
        document=summarize(session, doc),
        pages=[C.PageInfo(page_no=p.page_no, image_url=image_url(doc.id, p.page_no), width=p.width, height=p.height) for p in doc.pages],
        fields=[_field(session, f) for f in header],
        line_items=[C.LineItem(row=r, cells=cells) for r, cells in sorted(rows.items())])
