"""The single source of truth for the API contract (TRD Sections 4 and 5, NFR-6).

All coordinates are normalised 0..1 relative to the page image, origin top-left.
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

# ---- Section 4: enumerations -------------------------------------------------
FieldStatus = Literal["verified", "recovered", "needs_review", "unresolved", "unverified"]
DocumentStatus = Literal["verified", "partially_verified", "needs_review", "failed"]
JobState = Literal["queued", "running", "completed", "failed"]
Stage = Literal[
    "uploaded", "classification", "ocr", "extraction", "error_detection", "recovery",
    "source_verification", "report",
]
StageState = Literal["pending", "active", "done", "skipped", "failed"]
FailureCategory = Literal["F1", "F2", "F3", "F4", "F5", "F6", "NONE"]  # NONE: not diagnosed (System B)
AttemptOutcome = Literal["succeeded", "failed", "inconclusive"]
ValidatorStatus = Literal["pass", "fail", "na"]
DocCategory = Literal["invoice", "receipt", "other"]
ReviewDecision = Literal["accept", "correct", "reject"]
EventType = Literal[
    "job_started", "stage_changed", "field_extracted", "validation_result", "failure_detected",
    "recovery_started", "recovery_finished", "verification_result", "needs_review", "job_finished",
    "job_failed", "budget_warning",
]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---- 5.1 Document summary ----------------------------------------------------
class FieldCounts(Model):
    fields: int
    verified: int
    recovered: int
    needs_review: int
    unresolved: int
    unverified: int = 0


class InjectedFault(Model):
    """Ground truth for a demo or evaluation case: what was done to the document (TRD 15.2)."""
    fault: str
    params: dict[str, Any]
    seed: int
    category: str


class DocumentSummary(Model):
    id: str
    filename: str
    category: DocCategory
    category_source: Literal["auto", "user"]
    status: DocumentStatus
    page_count: int
    uploaded_at: str
    counts: FieldCounts
    attempts_total: int
    is_sample: bool
    processing: bool = False  # a job is queued or running
    injected_fault: InjectedFault | None = None  # set only for demo or evaluation cases made with the fault library


# ---- 5.2 Document result -----------------------------------------------------
class PageInfo(Model):
    page_no: int
    image_url: str
    width: int
    height: int


class Source(Model):
    page_no: int
    bbox: list[float] | None = Field(default=None, min_length=4, max_length=4)
    method: str
    tool_version: str


class ValidatorResult(Model):
    name: str
    status: ValidatorStatus
    detail: str | None = None


class Candidate(Model):
    value_raw: str | None
    origin: str
    accepted: bool | None = None
    superseded_by_attempt: str | None = None
    rejected_reason: str | None = None


class ReviewInfo(Model):
    decision: ReviewDecision
    reviewer: str
    corrected_value: str | None = None
    created_at: str


class ExtractedField(Model):
    key: str
    label: str
    group: str
    value_raw: str | None
    value_norm: dict[str, Any] | None = None
    status: FieldStatus
    heuristic_confidence: float | None = Field(default=None, ge=0, le=1)
    source: Source | None = None
    validators: list[ValidatorResult] = []
    candidates: list[Candidate] = []
    attempt_ids: list[str] = []
    unresolved_reason: str | None = None
    review: ReviewInfo | None = None
    id: str | None = None


class LineItem(Model):
    row: int
    cells: dict[str, ExtractedField]


class DocumentResult(Model):
    document: DocumentSummary
    pages: list[PageInfo]
    fields: list[ExtractedField]
    line_items: list[LineItem] = []


class DeleteAllResult(Model):
    deleted: int


# ---- 5.3 Recovery history ----------------------------------------------------
class Failure(Model):
    category: FailureCategory
    signals: dict[str, float | bool | str | None] = {}
    detector: str


class ValueSnapshot(Model):
    value_raw: str | None
    validators: list[ValidatorResult] = []


class RecoveryAttempt(Model):
    id: str
    field_key: str
    failure: Failure | None = None
    action: str
    params: dict[str, Any] = {}
    policy: str | None = None
    before: ValueSnapshot | None = None
    after: ValueSnapshot | None = None
    outcome: AttemptOutcome
    cost_usd: float = 0.0
    latency_ms: int = 0
    started_at: str | None = None
    ended_at: str | None = None


class UnresolvedEntry(Model):
    field_key: str
    reason: str
    candidates: list[str] = []


class RecoveryHistory(Model):
    document_id: str
    attempts: list[RecoveryAttempt]
    unresolved: list[UnresolvedEntry] = []
    errors_detected: int = 0


class HistoryExport(Model):
    """Everything VERIX holds about one document, for the user to save (file contents excluded)."""
    exported_at: str
    document: DocumentSummary
    result: DocumentResult
    recovery: RecoveryHistory


# ---- 5.4 Processing events (SSE) ---------------------------------------------
class ProcessingEvent(Model):
    seq: int | None = None  # monotonically increasing; the SSE id and the `after` cursor for the polling fallback
    ts: str
    document_id: str
    type: EventType
    stage: Stage | None = None
    state: StageState | None = None
    detail: str | None = None
    data: dict[str, Any] | None = None


# ---- 5.5 Overview ------------------------------------------------------------
class OverviewTotals(Model):
    processed: int
    verified: int
    recovered: int
    needs_review: int


class OverviewRecovery(Model):
    attempts: int
    succeeded: int
    failed: int


class OverviewMetrics(Model):
    totals: OverviewTotals
    recovery: OverviewRecovery
    recent: list[DocumentSummary]
    is_sample: bool


# ---- Review, reports, jobs, errors -------------------------------------------
class ReviewItem(Model):
    id: str
    document_id: str
    filename: str
    field_key: str
    field_label: str
    reason: str
    status: Literal["pending", "decided"]
    risk: float
    page_no: int | None = None
    bbox: list[float] | None = None
    image_url: str | None = None
    page_width: int | None = None
    page_height: int | None = None
    candidates: list[Candidate] = []
    failed_attempts: int = 0


class ReviewDecisionRequest(Model):
    decision: ReviewDecision
    corrected_value: str | None = None


class ReviewEvent(Model):
    id: str
    review_item_id: str
    decision: ReviewDecision
    corrected_value: str | None = None
    reviewer: str
    created_at: str


class ReportRow(Model):
    document: DocumentSummary
    generated_at: str
    unresolved: int


class Job(Model):
    id: str
    document_id: str
    state: JobState
    system: Literal["A", "B", "C", "D"] = "C"
    started_at: str | None = None
    ended_at: str | None = None
    error: str | None = None


class ProcessRequest(Model):
    system: Literal["A", "B", "C", "D"] | None = None
    config_overrides: dict[str, Any] | None = None


class DemoFaultRequest(Model):
    """Demo only. Apply a seeded fault to an uploaded document, or to a generated sample invoice when `document_id` is absent."""
    fault: str
    severity: Literal["low", "medium", "high"] = "medium"
    seed: int = 7
    params: dict[str, Any] | None = None
    document_id: str | None = None


class CategoryPatch(Model):
    category: DocCategory


class ErrorBody(Model):
    code: str
    message: str
    details: dict[str, Any] | None = None


class ErrorResponse(Model):
    error: ErrorBody


class Health(Model):
    status: str
    service: str
    dependencies: dict[str, str]
