"""Verification gate and status assignment (TRD Section 12).

The gate is the ONLY code that sets `verified` or `recovered`. A candidate becomes the field's current value only
when its aggregated verdict is eligible; the model saying "this is correct" is never an input. Candidates and
validation results are inserted, never updated (invariant 3).
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Candidate, Field, ReviewEvent, ReviewItem, ValidationResult
from app.validators.aggregate import Verdict
from app.validators.base import VerifierResult


@dataclass(frozen=True)
class NewCandidate:
    value_raw: str | None
    value_norm: dict[str, Any] | None
    page_no: int | None
    bbox: list[float] | None
    origin: str
    method: str = ""
    tool_version: str = ""
    run_id: int | None = None
    heuristic_confidence: float | None = None


def persist_results(session: Session, field: Field, cand: Candidate, results: dict[str, VerifierResult], verdict: Verdict) -> None:
    """Append one row per validator plus the gate record. The `gate` pass row is what `verified`/`recovered` must reference."""
    for name, r in sorted(results.items()):
        session.add(ValidationResult(field_id=field.id, candidate_id=cand.id, validator=name, status=r.status, score=r.score, detail=r.detail))
    session.add(ValidationResult(field_id=field.id, candidate_id=cand.id, validator="gate", status="pass" if verdict.eligible else "fail",
                                 detail="; ".join(verdict.reasons) or None, evidence=verdict.explanation()))
    session.flush()


def gate_passed(session: Session, candidate_id: int | None) -> bool:
    if candidate_id is None:
        return False
    return session.scalar(select(ValidationResult.id).where(ValidationResult.candidate_id == candidate_id, ValidationResult.validator == "gate",
                                                           ValidationResult.status == "pass").limit(1)) is not None


def ensure_review_item(session: Session, field: Field, reason: str) -> ReviewItem:
    item = session.scalar(select(ReviewItem).where(ReviewItem.field_id == field.id, ReviewItem.status == "pending"))
    if item is None:
        item = ReviewItem(id="rev_" + uuid.uuid4().hex[:8], field_id=field.id, reason=reason, status="pending")
        session.add(item)
    return item


def decide_extracted(session: Session, field: Field, cand: Candidate, results: dict[str, VerifierResult], verdict: Verdict) -> str:
    """First extraction: passes the gate -> verified; otherwise needs_review with the candidate retained."""
    persist_results(session, field, cand, results, verdict)
    if verdict.eligible:
        field.current_candidate_id, field.status, field.unresolved_reason = cand.id, "verified", None
    else:
        field.status = "needs_review"
        ensure_review_item(session, field, " ".join(dict.fromkeys(verdict.plain_reasons)) or "The value could not be confirmed.")
    session.flush()
    return field.status


def submit_recovery_candidate(session: Session, field: Field, data: NewCandidate, results: dict[str, VerifierResult], verdict: Verdict) -> Candidate:
    """Insert a NEW candidate. If it passes the gate it supersedes the current one and the field becomes `recovered`;
    otherwise it is retained as evidence with its rejection reason and the field keeps its status."""
    previous = field.current_candidate_id
    cand = Candidate(field_id=field.id, value_raw=data.value_raw, value_norm=data.value_norm, page_no=data.page_no, bbox=data.bbox,
                     run_id=data.run_id, method=data.method, tool_version=data.tool_version, origin=data.origin,
                     heuristic_confidence=data.heuristic_confidence,
                     supersedes_candidate_id=previous if verdict.eligible else None,
                     rejected_reason=None if verdict.eligible else (" ".join(dict.fromkeys(verdict.plain_reasons)) or "Did not pass the verification gate."))
    session.add(cand)
    session.flush()
    persist_results(session, field, cand, results, verdict)
    if verdict.eligible:
        field.current_candidate_id, field.status, field.unresolved_reason = cand.id, "recovered", None
    session.flush()
    return cand


def mark_needs_review(session: Session, field: Field, reason: str) -> None:
    """Budget exhausted or no category explains the failure. With no candidate there is nothing to review: unresolved."""
    if session.scalar(select(Candidate.id).where(Candidate.field_id == field.id).limit(1)) is None:
        mark_unresolved(session, field, reason)
        return
    field.status = "needs_review"
    item = ensure_review_item(session, field, reason)
    item.reason = reason  # the reviewer should see the latest explanation, including what recovery tried
    session.flush()


def close_review_item(session: Session, field: Field) -> None:
    """A field repaired by recovery no longer needs a person: its review item is closed as resolved (history stays)."""
    for item in session.scalars(select(ReviewItem).where(ReviewItem.field_id == field.id, ReviewItem.status == "pending")):
        item.status = "resolved"
    session.flush()


def mark_unresolved(session: Session, field: Field, reason: str) -> None:
    """No supportable value anywhere: the value is null (invariant 1). Candidates stay in history."""
    field.status, field.current_candidate_id, field.unresolved_reason = "unresolved", None, reason
    session.flush()


def apply_review(session: Session, field: Field, decision: str, reviewer: str, corrected_value: str | None = None) -> ReviewEvent:
    """A person's decision (invariant 6): attributed, appended, and never labelled machine-verified. A person's accept or correction
    does not make a field `verified` or `recovered`; those labels mean the machine gate passed, and the decision is shown beside the status."""
    if not reviewer.strip():
        raise ValueError("A review decision must be attributed to a reviewer.")
    if decision == "correct" and (not corrected_value or not corrected_value.strip()):
        raise ValueError("A correction needs a value.")
    item = session.scalar(select(ReviewItem).where(ReviewItem.field_id == field.id, ReviewItem.status == "pending"))
    if item is None:
        item = ReviewItem(id="rev_" + uuid.uuid4().hex[:8], field_id=field.id, reason="Reviewer decision", status="pending")
        session.add(item)
        session.flush()
    snap = {"status": field.status, "current_candidate_id": field.current_candidate_id, "unresolved_reason": field.unresolved_reason}
    ev = ReviewEvent(review_item_id=item.id, decision=decision, corrected_value=corrected_value.strip() if decision == "correct" and corrected_value else None,
                     reviewer=reviewer, snapshot=snap)
    session.add(ev)
    if decision == "correct":
        assert corrected_value is not None
        cand = Candidate(field_id=field.id, value_raw=corrected_value.strip(), value_norm=None, page_no=None, bbox=None, origin="reviewer",
                         method="reviewer", supersedes_candidate_id=field.current_candidate_id)
        session.add(cand)
        session.flush()
        field.current_candidate_id, field.unresolved_reason = cand.id, None
        field.status = "needs_review" if field.status in ("verified", "recovered", "unresolved", "unverified") else field.status
    elif decision == "reject":
        field.status, field.current_candidate_id, field.unresolved_reason = "unresolved", None, "Rejected by reviewer."
    item.status = "decided"
    session.flush()
    return ev


def undo_review(session: Session, item: ReviewItem, reviewer: str) -> ReviewEvent:
    """Take back the latest decision. Nothing is deleted: an `undo` event is appended and the field returns to the state saved with the
    decision. A correction's candidate stays in the history."""
    last = session.scalar(select(ReviewEvent).where(ReviewEvent.review_item_id == item.id).order_by(ReviewEvent.id.desc()).limit(1))
    if last is None or last.decision == "undo" or last.snapshot is None:
        raise ValueError("There is no decision to undo.")
    field = session.get(Field, item.field_id)
    assert field is not None
    snap = last.snapshot
    field.status, field.current_candidate_id, field.unresolved_reason = snap["status"], snap["current_candidate_id"], snap["unresolved_reason"]
    item.status = "pending"
    ev = ReviewEvent(review_item_id=item.id, decision="undo", reviewer=reviewer)
    session.add(ev)
    session.flush()
    return ev
