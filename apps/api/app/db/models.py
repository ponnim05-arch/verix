"""Relational model (TRD Section 6). Evidence is append-only: candidates are never updated or deleted."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String, Text, event, inspect
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    type_annotation_map = {dict[str, Any]: JSON, list[Any]: JSON}


class Document(Base):
    __tablename__ = "documents"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    filename: Mapped[str] = mapped_column(String)
    mime: Mapped[str] = mapped_column(String)
    sha256: Mapped[str] = mapped_column(String, index=True)
    storage_path: Mapped[str] = mapped_column(String)
    category: Mapped[str] = mapped_column(String, default="other")
    category_source: Mapped[str] = mapped_column(String, default="auto")
    status: Mapped[str] = mapped_column(String, default="needs_review")
    page_count: Mapped[int] = mapped_column(Integer, default=1)
    has_text_layer: Mapped[bool] = mapped_column(Boolean, default=False)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    injected_fault: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)  # ground truth for demo/eval cases: {fault, params, seed}
    uploaded_at: Mapped[datetime] = mapped_column(default=utcnow)
    pages: Mapped[list[Page]] = relationship(back_populates="document", order_by="Page.page_no", cascade="all, delete-orphan")


class Page(Base):
    __tablename__ = "pages"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True)
    page_no: Mapped[int] = mapped_column(Integer)
    image_path: Mapped[str] = mapped_column(String)
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    document: Mapped[Document] = relationship(back_populates="pages")


class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True)
    state: Mapped[str] = mapped_column(String, default="queued")
    system: Mapped[str] = mapped_column(String, default="C")
    config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    started_at: Mapped[datetime | None] = mapped_column(nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)


class JobStage(Base):
    __tablename__ = "job_stages"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id"), index=True)
    stage: Mapped[str] = mapped_column(String)
    state: Mapped[str] = mapped_column(String)
    started_at: Mapped[datetime | None] = mapped_column(nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(nullable=True)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)


class JobEvent(Base):
    """Append-only log of what a job did, in order. The SSE stream and the polling fallback both read this table."""
    __tablename__ = "job_events"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)  # global, monotonically increasing; used as SSE id and `after` cursor
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id"), index=True)
    ts: Mapped[datetime] = mapped_column(default=utcnow)
    type: Mapped[str] = mapped_column(String)
    stage: Mapped[str | None] = mapped_column(String, nullable=True)
    state: Mapped[str | None] = mapped_column(String, nullable=True)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    data: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)


class ProcessingRun(Base):
    __tablename__ = "processing_runs"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True)
    page_id: Mapped[int | None] = mapped_column(ForeignKey("pages.id"), nullable=True)
    stage: Mapped[str] = mapped_column(String)
    tool: Mapped[str] = mapped_column(String)
    tool_version: Mapped[str] = mapped_column(String, default="")
    params: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    started_at: Mapped[datetime] = mapped_column(default=utcnow)
    ended_at: Mapped[datetime | None] = mapped_column(nullable=True)
    status: Mapped[str] = mapped_column(String, default="ok")
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    tokens_in: Mapped[int] = mapped_column(Integer, default=0)
    tokens_out: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    output: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)  # e.g. OCR words, so later stages can re-use them


class Field(Base):
    __tablename__ = "fields"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True)
    key: Mapped[str] = mapped_column(String)
    label: Mapped[str] = mapped_column(String)
    grp: Mapped[str] = mapped_column(String)
    row_no: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String, default="unverified")
    current_candidate_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    unresolved_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class Candidate(Base):
    """Append-only. Recovery inserts a new row and links `supersedes_candidate_id`."""
    __tablename__ = "candidates"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    field_id: Mapped[str] = mapped_column(ForeignKey("fields.id"), index=True)
    value_raw: Mapped[str | None] = mapped_column(Text, nullable=True)
    value_norm: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    page_no: Mapped[int | None] = mapped_column(Integer, nullable=True)
    bbox: Mapped[list[Any] | None] = mapped_column(JSON, nullable=True)
    run_id: Mapped[int | None] = mapped_column(ForeignKey("processing_runs.id"), nullable=True)
    method: Mapped[str] = mapped_column(String, default="")
    tool_version: Mapped[str] = mapped_column(String, default="")
    origin: Mapped[str] = mapped_column(String)
    heuristic_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    supersedes_candidate_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rejected_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class ValidationResult(Base):
    __tablename__ = "validation_results"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    field_id: Mapped[str | None] = mapped_column(ForeignKey("fields.id"), nullable=True, index=True)
    candidate_id: Mapped[int | None] = mapped_column(ForeignKey("candidates.id"), nullable=True, index=True)
    validator: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class Failure(Base):
    __tablename__ = "failures"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True)
    field_id: Mapped[str | None] = mapped_column(ForeignKey("fields.id"), nullable=True)
    category: Mapped[str] = mapped_column(String)
    detector: Mapped[str] = mapped_column(String)
    signals: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class RecoveryAttempt(Base):
    __tablename__ = "recovery_attempts"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    failure_id: Mapped[int] = mapped_column(ForeignKey("failures.id"))
    field_id: Mapped[str] = mapped_column(ForeignKey("fields.id"), index=True)
    attempt_no: Mapped[int] = mapped_column(Integer)
    action: Mapped[str] = mapped_column(String)
    params: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    policy: Mapped[str] = mapped_column(String, default="rules")
    policy_context: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    produced_candidate_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    before_candidate_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    outcome: Mapped[str] = mapped_column(String)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime] = mapped_column(default=utcnow)
    ended_at: Mapped[datetime | None] = mapped_column(nullable=True)


class ReviewItem(Base):
    __tablename__ = "review_items"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    field_id: Mapped[str] = mapped_column(ForeignKey("fields.id"), index=True)
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String, default="pending")
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class ReviewEvent(Base):
    """Attributed and append-only (TRD 12.3 #6)."""
    __tablename__ = "review_events"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    review_item_id: Mapped[str] = mapped_column(ForeignKey("review_items.id"), index=True)
    decision: Mapped[str] = mapped_column(String)
    corrected_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewer: Mapped[str] = mapped_column(String)
    snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)  # the field's state before this decision, so an undo can restore it
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class EvalRun(Base):
    __tablename__ = "eval_runs"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    suite: Mapped[str] = mapped_column(String)
    system: Mapped[str] = mapped_column(String)
    config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    seed: Mapped[int] = mapped_column(Integer)
    started_at: Mapped[datetime] = mapped_column(default=utcnow)
    ended_at: Mapped[datetime | None] = mapped_column(nullable=True)


class EvalCase(Base):
    __tablename__ = "eval_cases"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    eval_run_id: Mapped[int] = mapped_column(ForeignKey("eval_runs.id"), index=True)
    case_id: Mapped[str] = mapped_column(String)
    injected_fault: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    ground_truth: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    output: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    flagged: Mapped[bool] = mapped_column(Boolean, default=False)
    final_status: Mapped[str] = mapped_column(String, default="")
    correct: Mapped[bool] = mapped_column(Boolean, default=False)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    document_id: Mapped[str | None] = mapped_column(String, nullable=True)


class DeletionTombstone(Base):
    """What is left after a user erases a document: that it happened, never what it contained (no filename, no values)."""
    __tablename__ = "deletion_tombstones"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    document_id: Mapped[str] = mapped_column(String, index=True)
    deleted_at: Mapped[datetime] = mapped_column(default=utcnow)
    fields: Mapped[int] = mapped_column(Integer, default=0)
    candidates: Mapped[int] = mapped_column(Integer, default=0)


# ---- append-only enforcement (invariant 3, TRD 12.3) -------------------------------------------
class AppendOnlyViolation(Exception):
    """Raised when code tries to modify or delete evidence. Recovery inserts a new row and links supersession."""


def _block_update(_mapper: object, _conn: object, target: object) -> None:
    if inspect(target).session is not None and inspect(target).session.is_modified(target, include_collections=False):
        raise AppendOnlyViolation(f"{type(target).__name__} rows are append-only")


def _block_delete(_mapper: object, _conn: object, target: object) -> None:
    raise AppendOnlyViolation(f"{type(target).__name__} rows are append-only")


for _model in (Candidate, ValidationResult, ReviewEvent, JobEvent):
    event.listen(_model, "before_update", _block_update)
    event.listen(_model, "before_delete", _block_delete)
