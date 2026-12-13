"""The healing loop (TRD 8.2): diagnose -> select -> recover -> verify, per field, inside a budget.

Fields are healed independently: one stubborn field never blocks the others. Actions that read the whole page serve every
field that chose them in one tool run. Proposed values are verified in a *joint* context (the other proposals from the same
reading stand in for the other fields' values), because totals, tax and subtotal are checked against each other and would
otherwise all fail together for lack of one another. Each field still needs its own gate pass; nothing becomes current,
`recovered` or `verified` except through `healing.gate` (FR-NI).
"""
from __future__ import annotations

import time
import uuid
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Candidate, Document, Failure, Field, RecoveryAttempt, ReviewItem, ValidationResult
from app.healing import gate
from app.healing.actions import ACTIONS, ActionEnv, ActionResult, OcrFactory, Target, with_origin
from app.healing.budgets import Budget
from app.healing.detector import DetectorConfig, Diagnosis, diagnose
from app.healing.features import ImageSignals, PdfSignals, Signals, image_signals, ocr_signals
from app.healing.invariants import assert_invariants
from app.healing.policy import ActionChoice, PolicyContext, RecoveryPolicy
from app.processing.extract import Extractor
from app.processing.ocr_base import OCREngine
from app.processing.pdf import analyze_text_layer
from app.providers.llm_base import LLMProvider
from app.services.results import counts_for, document_status
from app.services.verify import load_words
from app.storage import FileStore
from app.validators.aggregate import aggregate, build_verifiers, run_all
from app.validators.base import FieldView, ValidationContext, ValidatorConfig

Emit = Callable[[str, str, dict[str, Any] | None], None]  # (event type, detail, data)


@dataclass
class HealDeps:
    store: FileStore
    ocr: OCREngine
    ocr_alt: OCREngine
    ocr_factory: OcrFactory | None
    extractor: Extractor
    provider: LLMProvider | None
    validator_cfg: ValidatorConfig
    detector_cfg: DetectorConfig
    policy: RecoveryPolicy
    heal_cfg: dict[str, Any] = field(default_factory=dict)  # the `healing` section of the configuration
    diagnose: bool = True  # False for System B: failures are retried without being explained (TRD 8.3)
    diagnoser: Callable[[Signals, DetectorConfig], Diagnosis] | None = None  # System D: a trained classifier in place of the rules (TRD 8.3)
    on_diagnosis: Callable[[dict[str, Any]], None] | None = None  # episode logging for training (P9); never set in the product


@dataclass
class HealReport:
    recovered: int = 0
    needs_review: int = 0
    unresolved: int = 0
    attempts: int = 0
    failures: int = 0
    actions_run: int = 0
    stopped: str | None = None


@dataclass
class _State:
    attempts: int = 0
    failed: set[str] = field(default_factory=set)
    tool_error: str | None = None
    last_diag: Diagnosis | None = None
    announced: bool = False


def _now() -> datetime:
    return datetime.now(UTC)


def _latest_validators(session: Session, candidate_id: int | None) -> dict[str, ValidationResult]:
    if candidate_id is None:
        return {}
    latest: dict[str, ValidationResult] = {}
    for v in session.scalars(select(ValidationResult).where(ValidationResult.candidate_id == candidate_id).order_by(ValidationResult.id)):
        latest[v.validator] = v
    return latest


def _label(f: Field) -> str:
    return f.label if f.row_no is None else f"Item {f.row_no} {f.label}"


def _view(f: Field, value: str | None, norm: dict[str, Any] | None, page_no: int | None, bbox: list[float] | None) -> FieldView:
    box = (bbox[0], bbox[1], bbox[2], bbox[3]) if bbox else None
    return FieldView(f.id, f.key, f.row_no, value, norm, page_no, box)


def heal(session: Session, deps: HealDeps, doc_id: str, *, emit: Emit, budget: Budget) -> HealReport:
    doc = session.get(Document, doc_id)
    if doc is None:
        raise KeyError(doc_id)
    def say(type_: str, detail: str, data: dict[str, Any] | None) -> None:
        session.commit()  # the event log is written on its own connection: release our write lock first
        emit(type_, detail, data)

    report = HealReport()
    fields = list(session.scalars(select(Field).where(Field.document_id == doc.id).order_by(Field.id)))
    cands: dict[str, Candidate | None] = {f.id: session.get(Candidate, f.current_candidate_id) if f.current_candidate_id else None for f in fields}
    open_ids = [f.id for f in fields if f.status in ("needs_review", "unresolved")]
    if not open_ids:
        return report
    by_id = {f.id: f for f in fields}
    page = sorted(doc.pages, key=lambda p: p.page_no)[0]
    primary_by_page, secondary_by_page = load_words(session, doc)
    primary, secondary = primary_by_page.get(page.page_no, ()), secondary_by_page.get(page.page_no, ())
    png = deps.store.get(page.image_path)
    try:
        img: ImageSignals | None = image_signals(png)
    except Exception:  # an unreadable image must not stop recovery of the fields that can still be explained
        img = None
    pdf: PdfSignals | None = None
    if doc.mime == "application/pdf":
        info = analyze_text_layer(deps.store.get(doc.storage_path))
        pdf = PdfSignals(text_layer=info.has_text, chars_per_page=info.chars_per_page, garbage_ratio=info.garbage_ratio)

    env = ActionEnv(session=session, store=deps.store, doc=doc, page_no=page.page_no, page_png=png, primary=primary, secondary=secondary, ocr=deps.ocr,
                    ocr_alt=deps.ocr_alt, ocr_factory=deps.ocr_factory, extractor=deps.extractor, provider=deps.provider, cfg=deps.heal_cfg, image=img,
                    blur_threshold=deps.detector_cfg.blur_threshold, skew_threshold=deps.detector_cfg.skew_deg_max,
                    total_rows=len({f.row_no for f in fields if f.row_no is not None}))
    state: dict[str, _State] = defaultdict(_State)
    done: set[str] = set()   # fields whose outcome is final for this run

    def signals_for(fid: str) -> Signals:
        c, st = cands[fid], state[fid]
        val = _latest_validators(session, c.id if c else None)
        failed = tuple(sorted(n for n, v in val.items() if v.status == "fail" and n != "gate"))
        o = ocr_signals(primary, secondary, value=c.value_raw if c else None, bbox=(c.bbox[0], c.bbox[1], c.bbox[2], c.bbox[3]) if c and c.bbox else None,
                        margin=deps.validator_cfg.grounding_margin, low_conf=deps.detector_cfg.ocr_conf_min, image_height=page.height)
        g = val.get("grounding")
        return Signals(image=img, ocr=o, pdf=pdf, failed_validators=failed, grounding_score=g.score if g else None, tool_error=st.tool_error,
                       missing_required=c is None, attempt_index=st.attempts)

    def finalize(fid: str, why: str | None = None) -> None:
        f, c = by_id[fid], cands[fid]
        done.add(fid)
        if f.status == "recovered":
            return
        distinct = list(dict.fromkeys(x.value_raw for x in session.scalars(select(Candidate).where(Candidate.field_id == fid).order_by(Candidate.id))
                                      if x.value_raw))
        tried = state[fid].attempts
        diag = state[fid].last_diag
        if c is None:  # no supportable value: stays null with a plain reason (invariant 1)
            degraded = diag is not None and diag.category in ("F1", "F2", "F3", "F4")
            f.unresolved_reason = ("Could not be read reliably. Recovery did not find a value that passed verification." if degraded and tried
                                   else f.unresolved_reason or "Not found on the page.")
            f.status, f.current_candidate_id = "unresolved", None
            session.flush()
            return
        if not tried and not why:
            return  # nothing was attempted: the first-pass reason (for example "does not add up") stays as it is
        prior = session.scalar(select(ReviewItem.reason).where(ReviewItem.field_id == fid, ReviewItem.status == "pending"))
        parts = ["Recovery could not confirm this value." if tried else "Recovery was not attempted."]
        if len(distinct) > 1:
            parts.append("Readings: " + ", ".join(distinct) + ".")
        if why:
            parts.append(why)
        if prior and prior not in parts:
            parts.append(prior)
        gate.mark_needs_review(session, f, " ".join(parts))

    while True:
        live = [fid for fid in open_ids if fid not in done]
        if not live:
            break
        stop = budget.exhausted()
        if stop:
            report.stopped = stop
            for fid in live:
                finalize(fid, stop)
            break
        # diagnose and choose
        plan: dict[str, list[tuple[str, Signals, Diagnosis]]] = defaultdict(list)
        sigs = {fid: signals_for(fid) for fid in live}
        diagnoser = deps.diagnoser or diagnose
        diags = {fid: (diagnoser(sigs[fid], deps.detector_cfg) if deps.diagnose else Diagnosis("NONE", "off", ("Diagnosis is off for this system.",))) for fid in live}
        if deps.on_diagnosis is not None:
            for fid in live:
                deps.on_diagnosis({"key": by_id[fid].key, "row_no": by_id[fid].row_no, "attempt_index": state[fid].attempts, "signals": sigs[fid],
                                   "rules": diagnose(sigs[fid], deps.detector_cfg), "diagnosed": diags[fid]})
        explained = next((d for d in diags.values() if d.category in ("F1", "F2", "F3", "F4")), None)
        for fid in live:  # a number that fails to add up beside a value being repaired is repaired with it
            if diags[fid].category == "NONE" and "arithmetic" in sigs[fid].failed_validators and explained is not None:
                diags[fid] = Diagnosis(explained.category, "rules", ("This value does not add up with another one that is being repaired.",))
        for fid in live:
            f, st = by_id[fid], state[fid]
            sig, diag = sigs[fid], diags[fid]
            st.last_diag = diag
            if diag.category in ("F1", "F2", "F3", "F4") and not st.announced:
                st.announced = True
                report.failures += 1
                fail = Failure(document_id=doc.id, field_id=fid, category=diag.category, detector=diag.detector, signals=sig.flat())
                session.add(fail)
                say("failure_detected", f"{_label(f)}: {diag.reasons[0]}", {"key": f.key, "category": diag.category, "reasons": list(diag.reasons)})
            if (deps.diagnose and (not diag.explained or diag.category == "F5")) or not budget.field_ok(st.attempts):
                finalize(fid)
                continue
            ctx = PolicyContext(f.key, f.row_no, diag.category, sig.flat(), frozenset(st.failed), st.attempts,
                                frozenset(a for a, act in ACTIONS.items() if act.available(env)))
            choice = deps.policy.select(ctx)
            if choice is None:
                finalize(fid, "No further recovery action applies.")
                continue
            plan[choice.action_id].append((fid, sig, diag))
        session.flush()
        if not plan:
            continue
        for action_id, items in plan.items():
            stop = budget.exhausted()
            if stop:
                report.stopped = stop
                for fid, _s, _d in items:
                    finalize(fid, stop)
                continue
            _run_group(session, deps, env, budget, report, say, ACTIONS[action_id], items, by_id, cands, state, done, finalize, doc)
        session.commit()

    for f in fields:
        session.refresh(f)
    report.recovered = sum(1 for fid in open_ids if by_id[fid].status == "recovered")
    report.needs_review = sum(1 for fid in open_ids if by_id[fid].status == "needs_review")
    report.unresolved = sum(1 for fid in open_ids if by_id[fid].status == "unresolved")
    doc.status = document_status(counts_for(session, doc.id))
    session.flush()
    assert_invariants(session, doc.id)  # a broken invariant fails the job loudly instead of shipping a wrong label
    session.commit()
    return report


NUMERIC_KEYS = {"subtotal", "tax", "discount", "total", "unit_price", "amount", "qty"}


def _corroboration(f: Field, diag: Diagnosis) -> tuple[str, ...]:
    """On a page diagnosed as badly read (F1), a number must also add up with the others to be accepted."""
    return ("arithmetic",) if diag.category == "F1" and f.key in NUMERIC_KEYS else ()


def _run_group(session: Session, deps: HealDeps, env: ActionEnv, budget: Budget, report: HealReport, emit: Emit, action: Any,
               items: list[tuple[str, Signals, Diagnosis]], by_id: dict[str, Field], cands: dict[str, Candidate | None], state: dict[str, _State],
               done: set[str], finalize: Callable[..., None], doc: Document) -> None:
    attempt_ids = {fid: "att_" + uuid.uuid4().hex[:8] for fid, _s, _d in items}
    targets = [Target(by_id[fid], cands[fid]) for fid, _s, _d in items]
    started = _now()
    for fid, _s, _d in items:
        f = by_id[fid]
        emit("recovery_started", f"{_label(f)}: {action.id}", {"attempt_id": attempt_ids[fid], "field_key": f.key, "action": action.id})
    t0 = time.monotonic()
    result: ActionResult | None = None
    error: str | None = None
    try:
        result = action.run(env, targets)
    except Exception as exc:  # a tool failure is an F4 for these fields and is recorded as a failed attempt
        error = f"{type(exc).__name__}: {exc}"[:200]
    latency = int((time.monotonic() - t0) * 1000)
    budget.spend(result.cost_usd if result else 0.0)
    report.actions_run += 1

    diag_of = {fid: d for fid, _s, d in items}
    verdicts: dict[str, tuple[dict[str, Any], Any]] = {}
    if result is not None:
        env.last_evidence, env.last_verify = result.evidence, result.verify
        views = []
        for f in sorted(by_id.values(), key=lambda x: x.id):
            nc = result.candidates.get(f.id)
            c = cands[f.id]
            views.append(_view(f, nc.value_raw, nc.value_norm, nc.page_no, nc.bbox) if nc is not None
                         else _view(f, c.value_raw if c else None, c.value_norm if c else None, c.page_no if c else None, c.bbox if c else None))
        ctx = ValidationContext(doc.category, tuple(views), {env.page_no: result.evidence}, {env.page_no: result.verify}, deps.validator_cfg, date.today())
        allres = run_all(ctx, build_verifiers(deps.validator_cfg))
        for fid, _s, _d in items:
            if result.candidates.get(fid) is not None:
                res = allres.get(fid, {})
                verdicts[fid] = (res, aggregate(res, deps.validator_cfg, require_pass=_corroboration(by_id[fid], diag_of[fid])))

    for fid, sig, diag in items:
        f, st = by_id[fid], state[fid]
        before = cands[fid]
        st.attempts += 1
        report.attempts += 1
        produced: Candidate | None = None
        outcome = "inconclusive"
        if error:
            outcome = "failed"
            st.tool_error = error.split(":")[0]
        elif result is not None and fid in verdicts:
            res, verdict = verdicts[fid]
            produced = gate.submit_recovery_candidate(session, f, with_origin(result.candidates[fid], attempt_ids[fid]), res, verdict)  # type: ignore[arg-type]
            outcome = "succeeded" if verdict.eligible else "failed"
        st.failed.add(action.id)
        failure = session.scalar(select(Failure).where(Failure.field_id == fid).order_by(Failure.id.desc()).limit(1))
        if failure is None:  # an attempt always hangs off a recorded failure
            failure = Failure(document_id=doc.id, field_id=fid, category=diag.category, detector=diag.detector, signals=sig.flat())
            session.add(failure)
            session.flush()
        session.add(RecoveryAttempt(id=attempt_ids[fid], failure_id=failure.id, field_id=fid, attempt_no=st.attempts, action=action.id,
                                    params=(result.params if result else {}), policy=deps.policy.name, policy_context={"category": diag.category, "reasons": list(diag.reasons),
                                                                                   **getattr(deps.policy, "decisions", {}).get((f.key, f.row_no), {})},
                                    produced_candidate_id=produced.id if produced else None, before_candidate_id=before.id if before else None,
                                    outcome=outcome, cost_usd=(result.cost_usd / max(len(items), 1)) if result else 0.0, latency_ms=latency,
                                    started_at=started, ended_at=_now()))
        session.flush()
        if outcome == "succeeded":
            cands[fid] = produced
            gate.close_review_item(session, f)
            done.add(fid)
        deps.policy.update(PolicyContext(f.key, f.row_no, diag.category, sig.flat(), frozenset(st.failed), st.attempts, frozenset()),
                           ActionChoice(action.id), 1.0 if outcome == "succeeded" else 0.0)
        shown_after = produced.value_raw if produced else None
        emit("recovery_finished", f"{_label(f)}: {outcome}",
             {"attempt_id": attempt_ids[fid], "field_key": f.key, "action": action.id, "outcome": outcome,
              "before": before.value_raw if before else None, "after": shown_after})
        if outcome != "succeeded" and not budget.field_ok(st.attempts):
            finalize(fid)

