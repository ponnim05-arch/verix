"""Turn one finished run (one case, one system, one database) into per-field records. Only observations: no metric is computed here.

For every output slot the record keeps the first-pass reading, the gate's first-pass verdict, what the system finally presents, its
status, and the recovery attempts and diagnoses. Metrics are computed later, from these records and the ground truth alone.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Candidate, Failure, Field, RecoveryAttempt, ValidationResult
from eval.metrics.truth import base_key, canon, truth_slots

ACCEPTED_STATUSES = ("verified", "recovered")


def presented_candidate(system: str, field: Field, session: Session) -> Candidate | None:
    """What the system hands to the user as this field's value.

    A and B have the validators log only (TRD 8.3): whatever was read last is the output. C and D present the gate's choice: the
    current candidate, which is null for an unresolved field and never a candidate the gate rejected."""
    if system in ("A", "B"):
        return session.scalar(select(Candidate).where(Candidate.field_id == field.id, Candidate.origin != "reviewer").order_by(Candidate.id.desc()).limit(1))
    return session.get(Candidate, field.current_candidate_id) if field.current_candidate_id else None


def is_accepted(system: str, field: Field, shown: Candidate | None) -> bool:
    """Is the output handed on without a human looking at it? A and B accept every value; C and D only what the gate verified."""
    if shown is None:
        return False
    return True if system in ("A", "B") else field.status in ACCEPTED_STATUSES


LINE_KEYS = ("description", "qty", "unit_price", "amount")


def align_rows(extracted: dict[int, dict[str, set[str]]], truth_rows: list[dict[str, str | None]]) -> dict[int, str]:
    """Which printed row does each extracted row correspond to? Rows are matched by content, not by position, so one dropped row does not
    make every later row look wrong; a row that was dropped still counts as missing, and a garbled row still counts as wrong.

    Greedy by the number of equal cells (at least two to match by content). A row with less evidence takes the printed row at its own
    position if that is still free. Anything left over is an extra row (`x<n>`), whose values the page does not print."""
    pairs = sorted(((sum(1 for k in LINE_KEYS if truth_rows[t].get(k) is not None and truth_rows[t][k] in cells.get(k, set())), -abs(r - (t + 1)), r, t)
                    for r, cells in extracted.items() for t in range(len(truth_rows))), reverse=True)
    out: dict[int, str] = {}
    taken: set[int] = set()
    for score, _d, r, t in pairs:
        if score >= 2 and r not in out and t not in taken:
            out[r] = f"li{t + 1}"
            taken.add(t)
    for r in sorted(extracted):
        if r not in out:
            if r - 1 < len(truth_rows) and (r - 1) not in taken:
                out[r] = f"li{r}"
                taken.add(r - 1)
            else:
                out[r] = f"x{r}"
    return out


def field_records(session: Session, doc_id: str, system: str, truth: dict[str, Any]) -> list[dict[str, Any]]:
    slots = truth_slots(truth)
    failures: dict[str, list[Failure]] = {}
    for fl in session.scalars(select(Failure).where(Failure.document_id == doc_id).order_by(Failure.id)):
        failures.setdefault(fl.field_id or "", []).append(fl)
    info: list[tuple[Field, Candidate | None, Candidate | None]] = []
    for f in session.scalars(select(Field).where(Field.document_id == doc_id).order_by(Field.id)):
        first = session.scalar(select(Candidate).where(Candidate.field_id == f.id, Candidate.origin == "extract").order_by(Candidate.id).limit(1))
        info.append((f, first, presented_candidate(system, f, session)))
    cells: dict[int, dict[str, set[str]]] = {}
    for f, first, shown in info:
        if f.row_no is not None:
            seen = cells.setdefault(f.row_no, {}).setdefault(f.key, set())
            for c in (first, shown):
                v = canon(f.key, c.value_raw if c else None)
                if v is not None:
                    seen.add(v)
    n_truth = len(truth["line_items"])
    truth_rows = [{k: slots.get(f"li{i}.{k}") for k in LINE_KEYS} for i in range(1, n_truth + 1)]
    prefix = align_rows(cells, truth_rows)
    fields: dict[str, tuple[Field, Candidate | None, Candidate | None]] = {}
    for f, first, shown in info:
        fields[f.key if f.row_no is None else f"{prefix[f.row_no]}.{f.key}"] = (f, first, shown)
    recs: list[dict[str, Any]] = []
    for slot in sorted(set(slots) | set(fields)):
        t = slots.get(slot)
        rec: dict[str, Any] = {"slot": slot, "key": base_key(slot), "truth": t}
        if slot not in fields:  # the system produced no field here: a missing output when the page prints a value
            rec |= {"first_value": None, "first_status": "absent", "value": None, "status": "absent", "accepted": False, "attempts": 0, "recovered": False,
                    "confidence": None, "diagnoses": [], "actions": [], "outcomes": []}
            recs.append(rec)
            continue
        f, first, shown = fields[slot]
        first_gate = bool(first and session.scalar(select(ValidationResult.id).where(ValidationResult.candidate_id == first.id, ValidationResult.validator == "gate",
                                                                                       ValidationResult.status == "pass").limit(1)))
        attempts = list(session.scalars(select(RecoveryAttempt).where(RecoveryAttempt.field_id == f.id).order_by(RecoveryAttempt.attempt_no)))
        rec |= {
            "ref": f.key if f.row_no is None else f"r{f.row_no}.{f.key}",  # the extracted field's own identity (the slot is the printed row it was matched to)
            "first_value": canon(f.key, first.value_raw if first else None),
            "first_status": "verified" if first_gate else ("unresolved" if first is None else "needs_review"),  # the gate's verdict on the first reading
            "value": canon(f.key, shown.value_raw if shown else None),
            "status": f.status, "accepted": is_accepted(system, f, shown),
            "attempts": len(attempts), "recovered": f.status == "recovered",
            "confidence": shown.heuristic_confidence if shown else None,
            "diagnoses": [{"category": x.category, "detector": x.detector} for x in failures.get(f.id, [])],
            "actions": [a.action for a in attempts], "outcomes": [a.outcome for a in attempts],
        }
        recs.append(rec)
    return recs


def doc_observations(session: Session, doc_id: str) -> dict[str, Any]:
    cost = session.scalar(select(func.coalesce(func.sum(RecoveryAttempt.cost_usd), 0.0)).join(Field, Field.id == RecoveryAttempt.field_id).where(Field.document_id == doc_id))
    runs = session.scalar(select(func.count(func.distinct(RecoveryAttempt.started_at))).join(Field, Field.id == RecoveryAttempt.field_id).where(Field.document_id == doc_id))
    # time in recovery: one run serves several fields, so each distinct run (action and start time) is counted once
    seen: dict[Any, float] = {}
    for a in session.scalars(select(RecoveryAttempt).join(Field, Field.id == RecoveryAttempt.field_id).where(Field.document_id == doc_id)):
        seen[(a.action, a.started_at)] = (a.latency_ms or 0) / 1000
    return {"cost_usd": float(cost or 0.0), "recovery_runs": int(runs or 0), "recovery_s": round(sum(seen.values()), 4)}
