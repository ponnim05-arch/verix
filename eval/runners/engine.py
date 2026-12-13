"""Run one document through the real pipeline under one system (A, B or C) and return observations.

The engine uses the same extraction code, OCR engines, validators, gate, models and prompts for every system; only the healing
components differ (TRD 8.3 fairness rule). Each run gets a fresh in-memory database and file store.
"""
from __future__ import annotations

import tempfile
import time
from pathlib import Path
from typing import Any

from sqlalchemy.orm import sessionmaker

from app import deps
from app.config import load_yaml_config
from app.db.models import Base, Document
from app.db.session import make_engine
from app.healing.detector import DetectorConfig
from app.services.pipeline import ingest_document
from app.storage import LocalFileStore
from app.validators.base import ValidatorConfig
from app.workflow.graph import WorkflowDeps
from app.workflow.runner import JobRunner, create_job
from eval.metrics.records import doc_observations, field_records

SYSTEMS = ("A", "B", "C")


def check_fairness(cfg: dict[str, Any]) -> None:
    """B's attempt budget must equal C's (TRD 8.3). Refuse to run otherwise rather than report an unfair comparison."""
    h = cfg.get("healing", {})
    if int(h.get("blind_retry_n", -1)) != int(h.get("max_retries_per_field", -2)):
        raise ValueError("healing.blind_retry_n must equal healing.max_retries_per_field: System B and System C need the same attempt budget.")


def build_deps(factory: sessionmaker[Any], store: LocalFileStore, cfg: dict[str, Any]) -> WorkflowDeps:
    h = dict(cfg.get("healing", {}))
    return WorkflowDeps(factory=factory, store=store, ocr=deps.get_ocr(), ocr_alt=deps.get_ocr_alt(), extractor=deps.get_extractor(), provider=deps.get_provider(),
                        validator_cfg=ValidatorConfig.from_config(), ocr_factory=deps.ocr_factory, detector_cfg=DetectorConfig.from_config(), heal_cfg=h,
                        timeout_s=float(h.get("document_timeout_s", 120)))


def run_system(png: bytes, system: str, truth: dict[str, Any], *, filename: str = "case.png") -> dict[str, Any]:
    """Process one page under `system`; returns per-field records, document observations and the job outcome."""
    if system not in SYSTEMS:
        raise ValueError(f"Unknown system: {system}")
    cfg = load_yaml_config()
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    with tempfile.TemporaryDirectory() as tmp:
        store = LocalFileStore(Path(tmp))
        runner = JobRunner(build_deps(factory, store, cfg), inline=True)
        with factory() as s:
            doc = ingest_document(s, store, png, filename)
            s.commit()
            doc_id = doc.id
            job = create_job(s, doc_id, system)
        t0 = time.perf_counter()
        runner.run(job.id)
        latency = time.perf_counter() - t0
        with factory() as s:
            job_row = s.get(Document, doc_id)
            assert job_row is not None
            from app.db.models import Job
            j = s.get(Job, job.id)
            error = j.error if j else "job missing"
            recs = field_records(s, doc_id, system, truth)
            obs = doc_observations(s, doc_id)
    engine.dispose()
    return {"system": system, "records": recs, "latency_s": latency, "error": error, **obs}
