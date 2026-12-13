"""Run one document through the real pipeline under one system (A, B or C) and return observations.

The engine uses the same extraction code, OCR engines, validators, gate, models and prompts for every system; only the healing
components differ (TRD 8.3 fairness rule). Each run gets a fresh in-memory database and file store.
"""
from __future__ import annotations

import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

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

SYSTEMS = ("A", "B", "C")  # D (learned diagnosis and policy, P9) is opt-in: pass systems=("A", "B", "C", "D") once the models are trained
# Ablation variants (TRD 11.4 and the P10 plan). Each one changes exactly one component of C or D and goes through the same gate.
#   C_random  rules diagnosis, the recovery action chosen at random among the valid ones (is targeting better than chance?)
#   D_diag    learned diagnosis with the rule policy       (rules vs trained diagnosis)
#   D_pol     rules diagnosis with the learned bandit policy
VARIANTS = {"C_random": "C", "D_diag": "D", "D_pol": "D"}
ALL_SYSTEMS = (*SYSTEMS, "D", *VARIANTS)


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


_LEARNED: Any = None


def learned_parts() -> tuple[Any, Any]:
    """The saved System D models, loaded once per process. Each run gets its own policy object so decision logs never leak between documents."""
    global _LEARNED
    if _LEARNED is None:
        from app.healing.learned import load_learned
        _LEARNED = load_learned()
    diagnoser, template = _LEARNED
    from app.healing.learned import BanditPolicy
    return diagnoser, BanditPolicy(template.bandit, template.scale)


class RandomPolicy:
    """Ablation: one of the valid actions, chosen at random from a seed derived from the document, so a rerun gives the same choices."""
    name = "random"

    def __init__(self, seed: int) -> None:
        import random
        self.rng = random.Random(seed)

    def select(self, ctx: Any) -> Any:
        from app.healing.policy import ActionChoice, RulePolicy
        valid = [a for a in RulePolicy.ORDER.get(ctx.category, ()) if a in ctx.available and a not in ctx.failed_actions]
        return ActionChoice(self.rng.choice(valid)) if valid else None

    def update(self, ctx: Any, choice: Any, reward: float) -> None:
        return None


def run_system(png: bytes, system: str, truth: dict[str, Any], *, filename: str = "case.png", configure: Callable[[WorkflowDeps], None] | None = None,
               inspect: Callable[[Session, str], Any] | None = None, seed: int = 0) -> dict[str, Any]:
    """Process one page under `system`; returns per-field records, document observations and the job outcome.

    `configure` may change the workflow dependencies (episode logging); `inspect` reads the database before it is discarded."""
    if system not in ALL_SYSTEMS:
        raise ValueError(f"Unknown system: {system}")
    cfg = load_yaml_config()
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    with tempfile.TemporaryDirectory() as tmp:
        store = LocalFileStore(Path(tmp))
        wd = build_deps(factory, store, cfg)
        base = VARIANTS.get(system, system)  # the job, the gate and the presentation of results are those of C or D
        if system in ("D", "D_diag", "D_pol"):
            diagnoser, bandit = learned_parts()
            if system != "D_pol":
                wd.diagnoser = diagnoser
            if system != "D_diag":
                wd.policy = bandit
        elif system == "C_random":
            wd.policy = RandomPolicy(seed)
        if configure is not None:
            configure(wd)
        runner = JobRunner(wd, inline=True)
        with factory() as s:
            doc = ingest_document(s, store, png, filename)
            s.commit()
            doc_id = doc.id
            job = create_job(s, doc_id, base)
        t0 = time.perf_counter()
        runner.run(job.id)
        latency = time.perf_counter() - t0
        with factory() as s:
            job_row = s.get(Document, doc_id)
            assert job_row is not None
            from app.db.models import Job
            j = s.get(Job, job.id)
            error = j.error if j else "job missing"
            recs = field_records(s, doc_id, base, truth)
            obs = doc_observations(s, doc_id)
            extra = inspect(s, doc_id) if inspect is not None else None
    engine.dispose()
    return {"system": system, "records": recs, "latency_s": latency, "error": error, "extra": extra, **obs}
