"""Read side: build contract objects from rows. Nothing is computed that is not stored (FR-NI)."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Candidate, Document, Failure, Field, Job, RecoveryAttempt, ReviewEvent, ReviewItem, ValidationResult
from app.schemas import contract as C


def iso(dt: object) -> str:
    return dt.isoformat().replace("+00:00", "Z") if hasattr(dt, "isoformat") else str(dt)


CONTRACT_ORIGIN = {"extract": "initial_extraction"}  # internal origin -> contract vocabulary (attempt ids pass through)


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
                             attempts_total=attempts, is_sample=doc.is_sample,
                             injected_fault=C.InjectedFault(**doc.injected_fault) if doc.injected_fault else None,
                             processing=session.scalar(select(Job.id).where(Job.document_id == doc.id, Job.state.in_(("queued", "running"))).limit(1)) is not None)


def _field(session: Session, f: Field) -> C.ExtractedField:
    cands = session.scalars(select(Candidate).where(Candidate.field_id == f.id).order_by(Candidate.id)).all()
    cur = next((c for c in cands if c.id == f.current_candidate_id), None)
    attempts = session.scalars(select(RecoveryAttempt.id).where(RecoveryAttempt.field_id == f.id).order_by(RecoveryAttempt.attempt_no)).all()
    review = session.execute(select(ReviewEvent).join(ReviewItem, ReviewItem.id == ReviewEvent.review_item_id)
                             .where(ReviewItem.field_id == f.id).order_by(ReviewEvent.id.desc())).scalars().first()
    if review is not None and review.decision == "undo":
        review = None  # the latest decision was taken back
    validators: list[C.ValidatorResult] = []
    if cur:
        latest: dict[str, ValidationResult] = {}
        for v in session.scalars(select(ValidationResult).where(ValidationResult.candidate_id == cur.id).order_by(ValidationResult.id)):
            if v.validator != "gate":
                latest[v.validator] = v
        validators = [C.ValidatorResult(name=v.validator, status=v.status, detail=v.detail) for v in latest.values()]
    source = None
    if cur and cur.page_no is not None:
        source = C.Source(page_no=cur.page_no, bbox=cur.bbox, method=cur.method, tool_version=cur.tool_version)
    return C.ExtractedField(
        id=f.id, key=f.key, label=f.label, group=f.grp, value_raw=cur.value_raw if cur else None, value_norm=cur.value_norm if cur else None,
        status=f.status,
        heuristic_confidence=cur.heuristic_confidence if cur else None, source=source, validators=validators,
        candidates=[C.Candidate(value_raw=c.value_raw, origin=CONTRACT_ORIGIN.get(c.origin, c.origin), accepted=(c.id == f.current_candidate_id) if f.status in ("verified", "recovered") else None,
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


def review_items(session: Session) -> list[C.ReviewItem]:
    """Pending review items, riskiest first. `risk` is a sort key (share of applicable checks that failed), not a probability."""
    out: list[C.ReviewItem] = []
    for item in session.scalars(select(ReviewItem).where(ReviewItem.status == "pending").order_by(ReviewItem.created_at)):
        f = session.get(Field, item.field_id)
        if f is None:
            continue
        doc = session.get(Document, f.document_id)
        if doc is None:
            continue
        ef = _field(session, f)
        applicable = [v for v in ef.validators if v.status != "na"]
        risk = round(sum(v.status == "fail" for v in applicable) / len(applicable), 3) if applicable else 1.0
        page = next((p for p in doc.pages if ef.source and p.page_no == ef.source.page_no), None)
        failed = session.scalar(select(func.count()).select_from(RecoveryAttempt).where(RecoveryAttempt.field_id == f.id, RecoveryAttempt.outcome != "succeeded")) or 0
        label = f.label if f.row_no is None else f"Item {f.row_no} {f.label}"
        out.append(C.ReviewItem(id=item.id, document_id=doc.id, filename=doc.filename, field_key=f.key if f.row_no is None else f"li{f.row_no}.{f.key}",
                                field_label=label, reason=item.reason, status="pending", risk=risk, page_no=ef.source.page_no if ef.source else None,
                                bbox=ef.source.bbox if ef.source else None, image_url=image_url(doc.id, page.page_no) if page else None,
                                page_width=page.width if page else None, page_height=page.height if page else None,
                                candidates=ef.candidates, failed_attempts=failed))
    return sorted(out, key=lambda r: -r.risk)


def field_key(f: Field) -> str:
    """The key the screens use for a field: header fields by name, line-item cells as `li<row>.<cell>`."""
    return f.key if f.row_no is None else f"li{f.row_no}.{f.key}"


def _snapshot(session: Session, candidate_id: int | None) -> C.ValueSnapshot | None:
    if candidate_id is None:
        return None
    cand = session.get(Candidate, candidate_id)
    if cand is None:
        return None
    latest: dict[str, ValidationResult] = {}
    for v in session.scalars(select(ValidationResult).where(ValidationResult.candidate_id == candidate_id).order_by(ValidationResult.id)):
        if v.validator != "gate":
            latest[v.validator] = v
    return C.ValueSnapshot(value_raw=cand.value_raw, validators=[C.ValidatorResult(name=v.validator, status=v.status, detail=v.detail) for v in latest.values()])


def build_recovery(session: Session, doc: Document) -> C.RecoveryHistory:
    """Every attempt, failed ones included (FR-NI-3), and what is still unresolved or held for review, with all readings."""
    fields = {f.id: f for f in session.scalars(select(Field).where(Field.document_id == doc.id))}
    attempts: list[C.RecoveryAttempt] = []
    rows = session.scalars(select(RecoveryAttempt).where(RecoveryAttempt.field_id.in_(list(fields))).order_by(RecoveryAttempt.started_at, RecoveryAttempt.attempt_no)).all() if fields else []
    for a in rows:
        failure = session.get(Failure, a.failure_id)
        attempts.append(C.RecoveryAttempt(
            id=a.id, field_key=field_key(fields[a.field_id]),
            failure=C.Failure(category=failure.category, signals=failure.signals, detector=failure.detector) if failure else None,
            action=a.action, params=a.params, policy=a.policy, before=_snapshot(session, a.before_candidate_id), after=_snapshot(session, a.produced_candidate_id),
            outcome=a.outcome, cost_usd=a.cost_usd, latency_ms=a.latency_ms, started_at=iso(a.started_at), ended_at=iso(a.ended_at) if a.ended_at else None))
    unresolved: list[C.UnresolvedEntry] = []
    for f in sorted(fields.values(), key=lambda x: (x.row_no is not None, x.row_no or 0, x.id)):
        if f.status not in ("needs_review", "unresolved"):
            continue
        values = list(dict.fromkeys(c.value_raw for c in session.scalars(select(Candidate).where(Candidate.field_id == f.id).order_by(Candidate.id)) if c.value_raw))
        reason = f.unresolved_reason if f.status == "unresolved" else session.scalar(select(ReviewItem.reason).where(ReviewItem.field_id == f.id).order_by(ReviewItem.created_at.desc()).limit(1))
        unresolved.append(C.UnresolvedEntry(field_key=field_key(f), reason=reason or "", candidates=values))
    errors = session.scalar(select(func.count(func.distinct(Failure.field_id))).where(Failure.document_id == doc.id)) or 0
    return C.RecoveryHistory(document_id=doc.id, attempts=attempts, unresolved=unresolved, errors_detected=errors)
