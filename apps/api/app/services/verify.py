"""Verification stage: independent second reading, validators, gate. Stages `error_detection` and `source_verification`."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Candidate, Document, Field, ProcessingRun
from app.healing import gate
from app.healing.invariants import assert_invariants
from app.processing.ocr_base import OCREngine
from app.processing.types import Word
from app.services.results import counts_for, document_status
from app.storage import FileStore
from app.validators.aggregate import aggregate, build_verifiers, run_all
from app.validators.base import FieldView, ValidationContext, ValidatorConfig, VerifierResult


def _now() -> datetime:
    return datetime.now(UTC)


def _words(run: ProcessingRun) -> tuple[Word, ...]:
    out = (run.output or {}).get("words", [])
    return tuple(Word(w["t"], tuple(w["b"]), w["c"]) for w in out)


def load_words(session: Session, doc: Document) -> tuple[dict[int, tuple[Word, ...]], dict[int, tuple[Word, ...]]]:
    """Primary and secondary readings per page, from the persisted OCR runs."""
    page_no = {p.id: p.page_no for p in doc.pages}
    primary: dict[int, tuple[Word, ...]] = {}
    secondary: dict[int, tuple[Word, ...]] = {}
    for r in session.scalars(select(ProcessingRun).where(ProcessingRun.document_id == doc.id, ProcessingRun.stage == "ocr").order_by(ProcessingRun.id)):
        if r.page_id is None:
            continue
        target = secondary if (r.params or {}).get("role") == "secondary" else primary
        target.setdefault(page_no[r.page_id], _words(r))
    return primary, secondary


def ensure_secondary_reading(session: Session, store: FileStore, doc: Document, ocr_alt: OCREngine) -> None:
    """A second reading from a different engine configuration (ASSUMPTIONS A1/A8). Text-layer PDFs get an OCR reading."""
    _, secondary = load_words(session, doc)
    for p in doc.pages:
        if p.page_no in secondary:
            continue
        t0 = _now()
        r = ocr_alt.read(store.get(p.image_path))
        session.add(ProcessingRun(document_id=doc.id, page_id=p.id, stage="ocr", tool=r.engine, tool_version=r.version,
                                  params={"role": "secondary", "mean_conf": r.mean_conf, **{k: v for k, v in r.params.items()}},
                                  started_at=t0, ended_at=_now(), status="ok",
                                  output={"words": [{"t": w.text, "b": list(w.bbox), "c": w.conf} for w in r.words]}))
    session.flush()


def build_context(session: Session, doc: Document, cfg: ValidatorConfig, today: date | None = None) -> tuple[ValidationContext, dict[str, Field], dict[str, Candidate]]:
    primary, secondary = load_words(session, doc)
    fields = list(session.scalars(select(Field).where(Field.document_id == doc.id).order_by(Field.id)))
    views: list[FieldView] = []
    cands: dict[str, Candidate] = {}
    for f in fields:
        c = session.get(Candidate, f.current_candidate_id) if f.current_candidate_id else None
        if c is not None:
            cands[f.id] = c
        views.append(FieldView(f.id, f.key, f.row_no, c.value_raw if c else None, c.value_norm if c else None, c.page_no if c else None,
                               tuple(c.bbox) if c and c.bbox else None))
    ctx = ValidationContext(doc.category, tuple(views), primary, secondary, cfg, today or date.today())
    return ctx, {f.id: f for f in fields}, cands


@dataclass
class Detection:
    """Output of the error-detection stage, handed to source verification (held in the workflow state, never written to a field)."""
    results: dict[str, dict[str, VerifierResult]]
    pending: set[str]
    failing: dict[str, list[str]]  # field_id -> failed validator names


def stage_error_detection(session: Session, doc_id: str, *, cfg: ValidatorConfig | None = None, today: date | None = None) -> Detection:
    """Format and consistency checks (schema, arithmetic) over everything that was extracted."""
    doc = session.get(Document, doc_id)
    if doc is None:
        raise KeyError(doc_id)
    cfg = cfg or ValidatorConfig.from_config()
    ctx, fields, cands = build_context(session, doc, cfg, today)
    pending = {fid for fid, f in fields.items() if fid in cands and f.status == "unverified"}
    t0 = _now()
    group = [v for v in build_verifiers(cfg) if v.name in GROUP_DETECT]
    results = run_all(ctx, group)
    failing = {fid: sorted(n for n, r in per.items() if r.status == "fail") for fid, per in results.items() if fid in pending}
    failing = {k: v for k, v in failing.items() if v}
    if pending:
        session.add(ProcessingRun(document_id=doc.id, stage="error_detection", tool="validators.schema+arithmetic", started_at=t0, ended_at=_now(),
                                  status="ok", params=_params(cfg)))
        session.commit()
    return Detection(results, pending, failing)


def stage_source_verification(session: Session, store: FileStore, doc_id: str, *, ocr_alt: OCREngine, detection: Detection | None = None,
                              cfg: ValidatorConfig | None = None, today: date | None = None) -> Document:
    """Independent second reading, grounding/legibility/cross-engine checks, then the gate decides each field."""
    doc = session.get(Document, doc_id)
    if doc is None:
        raise KeyError(doc_id)
    cfg = cfg or ValidatorConfig.from_config()
    detection = detection or stage_error_detection(session, doc_id, cfg=cfg, today=today)
    if not detection.pending:
        return doc
    t0 = _now()
    try:
        ensure_secondary_reading(session, store, doc, ocr_alt)
    except Exception as exc:  # noqa: BLE001  a failed second reading is a tool failure (F4), not a reason to lose the document
        # Without an independent reading no field can pass the cross-engine check, so every pending field is held for review (never accepted on one
        # reading) and recovery may retry with another configuration. The failure is stored as a failed run so it is visible, not hidden.
        session.add(ProcessingRun(document_id=doc.id, stage="ocr", tool="ocr_secondary", params={"role": "secondary"}, started_at=t0, ended_at=_now(),
                                  status="failed", error=f"{type(exc).__name__}: {exc}"))
        session.flush()
    ctx, fields, cands = build_context(session, doc, cfg, today)
    group = [v for v in build_verifiers(cfg) if v.name not in GROUP_DETECT]
    results: dict[str, dict[str, VerifierResult]] = {fid: dict(per) for fid, per in detection.results.items()}
    for fid, per in run_all(ctx, group).items():
        results.setdefault(fid, {}).update(per)
    for fid in sorted(detection.pending):
        res = results.get(fid, {})
        gate.decide_extracted(session, fields[fid], cands[fid], res, aggregate(res, cfg))
    session.add(ProcessingRun(document_id=doc.id, stage="source_verification", tool="validators.grounding+legibility+crossengine+gstin+gst_consistency+gate",
                              started_at=t0, ended_at=_now(), status="ok", params=_params(cfg)))
    doc.status = document_status(counts_for(session, doc.id))
    session.flush()
    assert_invariants(session, doc.id)  # a broken invariant fails the job loudly instead of shipping a wrong label
    session.commit()
    return doc


def verify_document(session: Session, store: FileStore, doc_id: str, *, ocr_alt: OCREngine, cfg: ValidatorConfig | None = None,
                    today: date | None = None) -> Document:
    cfg = cfg or ValidatorConfig.from_config()
    det = stage_error_detection(session, doc_id, cfg=cfg, today=today)
    return stage_source_verification(session, store, doc_id, ocr_alt=ocr_alt, detection=det, cfg=cfg, today=today)


GROUP_DETECT = {"schema", "arithmetic"}


def _params(cfg: ValidatorConfig) -> dict[str, Any]:
    return {"arithmetic_tolerance": cfg.arithmetic_tolerance, "grounding_min_ratio": cfg.grounding_min_ratio,
            "require_independent_soft_pass": cfg.require_independent_soft_pass}
