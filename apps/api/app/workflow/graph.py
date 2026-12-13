"""The processing workflow as a LangGraph graph (TRD 8.2).

    ingest -> parse_ocr -> classify -> extract -> validate -> source_verify -> (decision) -> recovery -> report

`recovery` runs only when fields were held for review; its body is the healing loop from P7. A node failure ends the
job through `job_failed` and never leaves a half-written label: the gate and invariants run inside `source_verify`.
"""
from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, TypedDict, cast

from langgraph.graph import END, START, StateGraph
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.config import load_yaml_config
from app.db.models import Candidate, Document, Field
from app.healing.actions import OcrFactory
from app.healing.budgets import Budget
from app.healing.detector import DetectorConfig, Diagnosis
from app.healing.features import Signals
from app.healing.loop import HealDeps, heal
from app.healing.policy import BlindRetryPolicy, RecoveryPolicy, RulePolicy
from app.processing.extract import Extractor
from app.processing.ocr_base import OCREngine
from app.providers.llm_base import LLMProvider
from app.services import pipeline, verify
from app.services.results import counts_for
from app.storage import FileStore
from app.validators.base import ValidatorConfig
from app.workflow.emitter import Emitter


@dataclass
class WorkflowDeps:
    factory: sessionmaker[Session]
    store: FileStore
    ocr: OCREngine
    ocr_alt: OCREngine
    extractor: Extractor
    provider: LLMProvider | None
    validator_cfg: ValidatorConfig
    timeout_s: float = 120.0
    stage_delay_s: float = 0.0  # demo pacing so stages are visible; 0 in production and tests
    ocr_factory: OcrFactory | None = None  # builds a differently configured engine for recovery action R2
    detector_cfg: DetectorConfig | None = None
    heal_cfg: dict[str, Any] | None = None  # the `healing` configuration section; read from the config file when None
    policy: RecoveryPolicy | None = None
    diagnoser: Callable[[Signals, DetectorConfig], Diagnosis] | None = None  # System D only: trained diagnosis in place of the rules
    on_diagnosis: Callable[[dict[str, Any]], None] | None = None  # P9 episode logging
    diagnose: bool = True  # False only for episode logging, where every held field is retried so each action's outcome can be recorded


class WorkState(TypedDict, total=False):
    document_id: str
    job_id: str
    system: str
    deadline: float
    detection: verify.Detection | None
    error: str | None


class JobAbortedError(Exception):
    pass


def build_graph(deps: WorkflowDeps) -> Any:
    def em(state: WorkState) -> Emitter:
        return Emitter(deps.factory, state["document_id"], state["job_id"])

    def stage_node(stage: str, active: str, body: Callable[[Session, WorkState, Emitter], tuple[str, dict[str, Any]]]) -> Callable[[WorkState], WorkState]:
        def run(state: WorkState) -> WorkState:
            if state.get("error"):
                return {}
            e = em(state)
            if time.monotonic() > state["deadline"]:
                e.emit("budget_warning", stage=stage, detail="Time limit reached")
                e.stage(stage, "failed", "Time limit reached")
                e.emit("job_failed", stage=stage, detail="The document took too long to process.")
                return {"error": "timeout"}
            e.stage(stage, "active", active)
            if deps.stage_delay_s:
                time.sleep(deps.stage_delay_s)
            try:
                with deps.factory() as s:
                    done_detail, update = body(s, state, e)
                e.stage(stage, "done", done_detail)
                return cast(WorkState, update)
            except Exception as exc:
                e.stage(stage, "failed", "This step failed")
                e.emit("job_failed", stage=stage, detail=f"{type(exc).__name__}: {exc}"[:300])
                return {"error": f"{stage}: {type(exc).__name__}: {exc}"}
        return run

    # ---- nodes ---------------------------------------------------------------------------------
    def ingest(s: Session, st: WorkState, e: Emitter) -> tuple[str, dict[str, Any]]:
        if s.get(Document, st["document_id"]) is None:
            raise KeyError(st["document_id"])
        return "Document uploaded", {}

    def parse_ocr(s: Session, st: WorkState, e: Emitter) -> tuple[str, dict[str, Any]]:
        pws = pipeline.stage_ocr(s, deps.store, st["document_id"], ocr=deps.ocr)
        return ("Text layer read" if pws and pws[0].tool == "pdf_text_layer" else "Text recognised"), {}

    def classify(s: Session, st: WorkState, e: Emitter) -> tuple[str, dict[str, Any]]:
        cat = pipeline.stage_classify(s, st["document_id"], provider=deps.provider)
        return cat.capitalize(), {}

    def extract(s: Session, st: WorkState, e: Emitter) -> tuple[str, dict[str, Any]]:
        doc = pipeline.stage_extract(s, deps.store, st["document_id"], extractor=deps.extractor)
        for f, c in s.execute(select(Field, Candidate).join(Candidate, Candidate.id == Field.current_candidate_id)
                              .where(Field.document_id == doc.id, Field.row_no.is_(None)).order_by(Candidate.id)):
            if c.bbox:
                e.emit("field_extracted", stage="extraction", detail=f.label, data={"key": f.key, "bbox": c.bbox, "page_no": c.page_no or 1})
        return "Fields extracted", {}

    def validate(s: Session, st: WorkState, e: Emitter) -> tuple[str, dict[str, Any]]:
        det = verify.stage_error_detection(s, st["document_id"], cfg=deps.validator_cfg)
        labels = {f.id: f for f in s.scalars(select(Field).where(Field.document_id == st["document_id"]))}
        for fid, names in sorted(det.failing.items()):
            f = labels[fid]
            e.emit("validation_result", stage="error_detection", detail=f.label if f.row_no is None else f"Item {f.row_no} {f.label}",
                   data={"key": f.key, "failed": names})
        return ("All checks passed" if not det.failing else f"{len(det.failing)} fields did not pass the checks"), {"detection": det}

    def source_verify(s: Session, st: WorkState, e: Emitter) -> tuple[str, dict[str, Any]]:
        verify.stage_source_verification(s, deps.store, st["document_id"], ocr_alt=deps.ocr_alt, detection=st.get("detection"), cfg=deps.validator_cfg)
        for f in s.scalars(select(Field).where(Field.document_id == st["document_id"]).order_by(Field.id)):
            if f.row_no is None:
                e.emit("verification_result", stage="source_verification", detail=f.label, data={"key": f.key, "status": f.status})
            if f.status == "needs_review":
                e.emit("needs_review", stage="source_verification", detail=f.label if f.row_no is None else f"Item {f.row_no} {f.label}", data={"key": f.key})
        c = counts_for(s, st["document_id"])
        return f"{c.verified} verified, {c.needs_review} need review", {}

    def needs_recovery(state: WorkState) -> str:
        if state.get("error"):
            return "end"
        if state.get("system", "C") == "A":
            return "skip"  # System A: no healing
        with deps.factory() as s:
            held = s.scalar(select(Field.id).where(Field.document_id == state["document_id"], Field.status.in_(("needs_review", "unresolved"))).limit(1))
        return "recovery" if held else "skip"

    def skip_recovery(state: WorkState) -> WorkState:
        why = "Recovery is off for this run" if state.get("system", "C") == "A" else "Nothing needed repair"
        em(state).stage("recovery", "skipped", why)
        return {}

    def recovery_body(s: Session, st: WorkState, e: Emitter) -> tuple[str, dict[str, Any]]:
        heal_cfg = deps.heal_cfg if deps.heal_cfg is not None else dict(load_yaml_config().get("healing", {}))
        blind = st.get("system", "C") == "B"  # System B: no diagnosis, same-step retries, same attempt budget as C (TRD 8.3)
        hd = HealDeps(store=deps.store, ocr=deps.ocr, ocr_alt=deps.ocr_alt, ocr_factory=deps.ocr_factory, extractor=deps.extractor, provider=deps.provider,
                      validator_cfg=deps.validator_cfg, detector_cfg=deps.detector_cfg or DetectorConfig.from_config(),
                      policy=BlindRetryPolicy() if blind else (deps.policy or RulePolicy()), heal_cfg=heal_cfg, diagnose=deps.diagnose and not blind,
                      diagnoser=None if blind else deps.diagnoser, on_diagnosis=deps.on_diagnosis)

        def emit(type_: str, detail: str, data: dict[str, Any] | None) -> None:
            e.emit(type_, stage="recovery", detail=detail, data=data)

        rep = heal(s, hd, st["document_id"], emit=emit, budget=Budget.from_config({"healing": heal_cfg}, deadline=st["deadline"]))
        for f in s.scalars(select(Field).where(Field.document_id == st["document_id"], Field.status == "recovered").order_by(Field.id)):
            if f.row_no is None:
                e.emit("verification_result", stage="recovery", detail=f.label, data={"key": f.key, "status": "recovered"})
        if not rep.failures and not rep.attempts:
            return "Nothing needed repair", {}
        bits = [f"{rep.recovered} repaired"] if rep.recovered else []
        if rep.needs_review:
            bits.append(f"{rep.needs_review} still need review")
        return (", ".join(bits) or "No field could be repaired"), {}

    def report(state: WorkState) -> WorkState:
        if state.get("error"):
            return {}
        e = em(state)
        e.stage("report", "active", "Preparing the report")
        with deps.factory() as s:
            c = counts_for(s, state["document_id"])
        e.stage("report", "done", "Report ready")
        e.emit("job_finished", detail=f"{c.verified + c.recovered} of {c.fields} fields verified, {c.needs_review} need review, {c.unresolved} not found",
               data={"counts": {"verified": c.verified, "recovered": c.recovered, "needs_review": c.needs_review + c.unverified}})
        return {}

    g: Any = StateGraph(WorkState)  # langgraph's overloads reject closures typed as Callable; the graph is exercised by tests
    g.add_node("ingest", stage_node("uploaded", "Receiving document", ingest))
    g.add_node("parse_ocr", stage_node("ocr", "Recognising text", parse_ocr))
    g.add_node("classify", stage_node("classification", "Reading layout and keywords", classify))
    g.add_node("extract", stage_node("extraction", "Extracting fields", extract))
    g.add_node("validate", stage_node("error_detection", "Checking totals and formats", validate))
    g.add_node("source_verify", stage_node("source_verification", "Checking values against the page", source_verify))
    g.add_node("recovery", stage_node("recovery", "Diagnosing and repairing failed fields", recovery_body))
    g.add_node("skip_recovery", skip_recovery)
    g.add_node("report", report)
    g.add_edge(START, "ingest")
    for a, b in [("ingest", "parse_ocr"), ("parse_ocr", "classify"), ("classify", "extract"), ("extract", "validate"), ("validate", "source_verify")]:
        g.add_edge(a, b)
    g.add_conditional_edges("source_verify", needs_recovery, {"recovery": "recovery", "skip": "skip_recovery", "end": END})
    g.add_edge("recovery", "report")
    g.add_edge("skip_recovery", "report")
    g.add_edge("report", END)
    return g.compile()
