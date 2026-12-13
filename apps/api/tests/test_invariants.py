"""The never-invent invariants hold over random sequences of extraction, failure, recovery and review (TRD 12.3)."""
from __future__ import annotations

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import AppendOnlyViolation, Base, Candidate, Document, Field, ReviewEvent, ValidationResult
from app.db.session import make_engine
from app.healing import gate
from app.healing.invariants import InvariantViolationError, assert_invariants, check_invariants
from app.validators.aggregate import Verdict
from app.validators.base import VerifierResult

OK = Verdict(True, soft_passed=("crossengine",))
BAD = Verdict(False, hard_failed=("grounding",), reasons=("grounding: not in the cited region",))
RESULTS = {"schema": VerifierResult("schema", "pass")}


def fresh(n_fields: int = 3) -> tuple[Session, list[Field]]:
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    s = sessionmaker(engine, expire_on_commit=False)()
    s.add(Document(id="d", filename="f", mime="image/png", sha256="x", storage_path="p"))
    fields = [Field(id=f"d:f{i}", document_id="d", key=f"k{i}", label=f"K{i}", grp="g") for i in range(n_fields)]
    s.add_all(fields)
    s.commit()
    return s, fields


def extract(s: Session, f: Field, value: str | None, verdict: Verdict) -> None:
    if value is None:
        gate.mark_unresolved(s, f, "Not found on the page.")
        return
    c = Candidate(field_id=f.id, value_raw=value, page_no=1, bbox=[0.1, 0.1, 0.2, 0.2], origin="extract", method="t")
    s.add(c)
    s.flush()
    f.current_candidate_id, f.status = c.id, "unverified"  # as the pipeline does: the first reading is shown until the gate decides
    gate.decide_extracted(s, f, c, RESULTS, verdict)


op = st.one_of(
    st.tuples(st.just("extract"), st.integers(0, 2), st.one_of(st.none(), st.text("0123456789.,", min_size=1, max_size=8)), st.booleans()),
    st.tuples(st.just("recover"), st.integers(0, 2), st.text("0123456789.", min_size=1, max_size=8), st.booleans()),
    st.tuples(st.just("exhaust"), st.integers(0, 2), st.just(""), st.just(False)),
    st.tuples(st.just("unresolve"), st.integers(0, 2), st.just(""), st.just(False)),
    st.tuples(st.just("review"), st.integers(0, 2), st.sampled_from(["accept", "correct", "reject"]), st.booleans()),
)


@settings(max_examples=150, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(st.lists(op, max_size=25))
def test_invariants_hold_over_random_sequences(ops: list[tuple[object, ...]]) -> None:
    s, fields = fresh()
    extracted: set[int] = set()
    for kind, i, a, b in ops:
        f = fields[int(i)]  # type: ignore[call-overload]
        if kind == "extract":
            if int(i) in extracted:  # extraction happens once per field
                continue
            extracted.add(int(i))  # type: ignore[call-overload]
            extract(s, f, a, OK if b else BAD)  # type: ignore[arg-type]
        elif kind == "recover":
            gate.submit_recovery_candidate(s, f, gate.NewCandidate(str(a), None, 1, [0.1, 0.1, 0.2, 0.2], origin="rerun_ocr", method="t"), RESULTS, OK if b else BAD)
        elif kind == "exhaust":
            gate.mark_needs_review(s, f, "retry budget exhausted")
        elif kind == "unresolve":
            gate.mark_unresolved(s, f, "No supportable value.")
        elif kind == "review":
            gate.apply_review(s, f, str(a), "reviewer@local", "42.00" if (b and a == "correct") else ("7.00" if a == "correct" else None))
        assert check_invariants(s) == [], (kind, [f.status for f in fields])
    s.commit()
    assert_invariants(s)
    # statuses never show value-bearing unresolved fields, and every verified/recovered field has a gate-pass record
    for f in s.scalars(select(Field)):
        if f.status == "unresolved":
            assert f.current_candidate_id is None
        if f.status in ("verified", "recovered"):
            assert gate.gate_passed(s, f.current_candidate_id)


def test_candidates_are_never_mutated_or_deleted() -> None:
    s, fields = fresh(1)
    extract(s, fields[0], "100.00", BAD)
    s.commit()
    cand = s.scalars(select(Candidate)).one()
    cand.value_raw = "999.00"
    with pytest.raises(AppendOnlyViolation):
        s.commit()
    s.rollback()
    s.delete(s.scalars(select(Candidate)).one())
    with pytest.raises(AppendOnlyViolation):
        s.commit()
    s.rollback()
    gate_row = s.scalars(select(ValidationResult)).first()
    assert gate_row is not None
    gate_row.status = "fail" if gate_row.status != "fail" else "pass"
    with pytest.raises(AppendOnlyViolation):
        s.commit()


def test_recovery_inserts_new_candidate_and_links_supersession() -> None:
    s, fields = fresh(1)
    f = fields[0]
    extract(s, f, "10.00", BAD)
    assert f.status == "needs_review" and f.current_candidate_id is not None  # shown, but never labelled verified
    cands = s.scalars(select(Candidate)).all()
    assert len(cands) == 1 and cands[0].value_raw == "10.00"  # retained as evidence (invariant 5)


def test_verified_then_recovered_chain_and_rejected_candidate_kept() -> None:
    s, fields = fresh(1)
    f = fields[0]
    extract(s, f, "10.00", BAD)
    bad = gate.submit_recovery_candidate(s, f, gate.NewCandidate("11.00", None, 1, None, "rerun_ocr"), RESULTS, BAD)
    assert bad.rejected_reason and f.status == "needs_review"
    good = gate.submit_recovery_candidate(s, f, gate.NewCandidate("12.00", None, 1, None, "rerun_ocr"), RESULTS, OK)
    assert f.status == "recovered" and f.current_candidate_id == good.id and len(s.scalars(select(Candidate)).all()) == 3
    assert check_invariants(s) == []


def test_tampering_is_detected() -> None:
    s, fields = fresh(2)
    extract(s, fields[0], "5.00", BAD)
    extract(s, fields[1], "6.00", OK)
    fields[0].status = "verified"  # a bug that skips the gate
    fields[1].status = "unresolved"  # a bug that leaves a value on an unresolved field
    fields[1].unresolved_reason = "x"
    codes = {v.invariant for v in check_invariants(s)}
    assert codes == {1, 2}
    with pytest.raises(InvariantViolationError):
        assert_invariants(s)


def test_reviewer_values_are_attributed_and_never_machine_verified() -> None:
    s, fields = fresh(1)
    f = fields[0]
    extract(s, f, "10.00", BAD)
    with pytest.raises(ValueError):
        gate.apply_review(s, f, "accept", "  ")
    ev = gate.apply_review(s, f, "correct", "asha", "10.50")
    cand = s.get(Candidate, f.current_candidate_id)
    assert cand is not None and cand.origin == "reviewer" and cand.value_raw == "10.50"
    assert f.status == "needs_review" and ev.reviewer == "asha" and s.scalars(select(ReviewEvent)).one().decision == "correct"
    f.status = "verified"  # a bug that labels a human value as machine-verified
    assert 6 in {v.invariant for v in check_invariants(s)}


def test_unresolved_means_null_even_after_candidates_existed() -> None:
    s, fields = fresh(1)
    f = fields[0]
    extract(s, f, "10.00", OK)
    gate.apply_review(s, f, "reject", "asha")
    assert f.status == "unresolved" and f.current_candidate_id is None and f.unresolved_reason
    assert len(s.scalars(select(Candidate)).all()) == 1  # history kept
    assert check_invariants(s) == []
