"""The six never-invent invariants (TRD 12.3). `check_invariants` returns every violation it can see in the database.

 1. unresolved => the field has no current value.
 2. verified / recovered => the current candidate has a gate-pass record (and its provenance matches the label).
 3. Candidates, validation results and review events are never modified (enforced by ORM guards in app.db.models;
    here we check supersession links are well formed).
 4. Validators return results only: they receive an immutable context and import no persistence layer (structural test).
 5. needs_review => every candidate is retained and exposed.
 6. Reviewer edits are attributed, appended, and never labelled machine-verified.
"""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Candidate, Field, ReviewEvent, ReviewItem, ValidationResult
from app.healing.gate import gate_passed


class InvariantViolationError(Exception):
    def __init__(self, violations: list[Violation]) -> None:
        super().__init__("; ".join(f"#{v.invariant} {v.field_id}: {v.message}" for v in violations))
        self.violations = violations


@dataclass(frozen=True)
class Violation:
    invariant: int
    field_id: str
    message: str


def check_invariants(session: Session, document_id: str | None = None) -> list[Violation]:
    stmt = select(Field)
    if document_id:
        stmt = stmt.where(Field.document_id == document_id)
    out: list[Violation] = []
    for f in session.scalars(stmt):
        cands = list(session.scalars(select(Candidate).where(Candidate.field_id == f.id).order_by(Candidate.id)))
        by_id = {c.id: c for c in cands}
        cur = by_id.get(f.current_candidate_id) if f.current_candidate_id is not None else None
        if f.current_candidate_id is not None and cur is None:
            out.append(Violation(2, f.id, "current candidate does not belong to this field"))

        if f.status == "unresolved" and f.current_candidate_id is not None:  # 1
            out.append(Violation(1, f.id, "unresolved field still has a value"))
        if f.status == "unresolved" and not f.unresolved_reason:
            out.append(Violation(1, f.id, "unresolved field has no recorded reason"))

        if f.status in ("verified", "recovered"):  # 2
            if cur is None:
                out.append(Violation(2, f.id, f"{f.status} field has no candidate"))
            else:
                if not gate_passed(session, cur.id):
                    out.append(Violation(2, f.id, f"{f.status} field's candidate has no gate-pass record"))
                if cur.origin == "reviewer":
                    out.append(Violation(6, f.id, "a reviewer's value is labelled machine-verified"))
                if f.status == "verified" and cur.origin != "extract":
                    out.append(Violation(2, f.id, "verified requires the first extraction"))
                if f.status == "recovered" and cur.origin == "extract":
                    out.append(Violation(2, f.id, "recovered requires a recovery candidate"))

        for c in cands:  # 3: supersession links are well formed
            if c.supersedes_candidate_id is not None and (c.supersedes_candidate_id not in by_id or c.supersedes_candidate_id >= c.id):
                out.append(Violation(3, f.id, f"candidate {c.id} has a malformed supersession link"))

        if f.status == "needs_review" and not cands:  # 5
            out.append(Violation(5, f.id, "needs_review field exposes no candidates"))

        reviewer_cands = [c for c in cands if c.origin == "reviewer"]  # 6
        if reviewer_cands:
            corrections = session.scalar(select(ReviewEvent.id).join(ReviewItem, ReviewItem.id == ReviewEvent.review_item_id)
                                         .where(ReviewItem.field_id == f.id, ReviewEvent.decision == "correct").limit(1))
            if corrections is None:
                out.append(Violation(6, f.id, "reviewer candidate has no review event"))
        for ev in session.scalars(select(ReviewEvent).join(ReviewItem, ReviewItem.id == ReviewEvent.review_item_id).where(ReviewItem.field_id == f.id)):
            if not ev.reviewer.strip():
                out.append(Violation(6, f.id, "review event is not attributed"))
    orphan = session.scalars(select(ValidationResult.id).where(ValidationResult.validator == "gate", ValidationResult.candidate_id.is_(None)).limit(1)).first()
    if orphan is not None:
        out.append(Violation(2, "-", "a gate record references no candidate"))
    return out


def assert_invariants(session: Session, document_id: str | None = None) -> None:
    v = check_invariants(session, document_id)
    if v:
        raise InvariantViolationError(v)
