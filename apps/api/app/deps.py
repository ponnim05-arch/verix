"""Dependency wiring. Engines and providers are chosen by configuration only (NFR-11); tests override these."""
from __future__ import annotations

from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, get_settings, load_yaml_config
from app.db.session import session_factory
from app.processing.extract import Extractor, LLMExtractor, RuleExtractor
from app.processing.ocr_base import OCREngine
from app.processing.ocr_tesseract import TesseractEngine
from app.providers import build_provider
from app.providers.llm_base import LLMProvider
from app.storage import FileStore, LocalFileStore
from app.storage_supabase import SupabaseFileStore
from app.validators.base import ValidatorConfig
from app.workflow.graph import WorkflowDeps
from app.workflow.runner import JobRunner


@lru_cache
def get_factory() -> sessionmaker[Session]:
    return session_factory()


def get_db(factory: Annotated[sessionmaker[Session], Depends(get_factory)]) -> Iterator[Session]:
    with factory() as s:
        yield s


def build_store(settings: Settings) -> FileStore:
    if settings.storage_backend == "supabase":
        missing = [f"VERIX_{n.upper()}" for n in ("supabase_url", "supabase_service_key") if not getattr(settings, n)]
        if missing:
            raise RuntimeError(f"VERIX_STORAGE_BACKEND=supabase needs {', '.join(missing)}")
        return SupabaseFileStore(settings.supabase_url, settings.supabase_service_key, settings.supabase_bucket)
    return LocalFileStore(settings.storage_dir)


@lru_cache
def get_store() -> FileStore:
    return build_store(get_settings())


@lru_cache
def get_provider() -> LLMProvider:
    return build_provider()


def _call_timeout() -> float:
    return float(load_yaml_config().get("ocr", {}).get("call_timeout_s", 0))


@lru_cache
def get_ocr() -> OCREngine:
    return TesseractEngine(psm=int(load_yaml_config().get("ocr", {}).get("psm", 6)), timeout_s=_call_timeout())


def get_extractor() -> Extractor:
    """Rules extractor by default; the model extractor only when a real provider is configured."""
    provider = get_provider()
    if get_settings().provider != "fake" and provider.name != "fake":
        return LLMExtractor(provider)
    return RuleExtractor()


@lru_cache
def get_ocr_alt() -> OCREngine:
    """Second reading from a differently-configured engine (ASSUMPTIONS A8); swap for PaddleOCR when available."""
    ocr = load_yaml_config().get("ocr", {})
    return TesseractEngine(psm=int(ocr.get("secondary_psm", 4)), name="tesseract_alt", preprocess=ocr.get("secondary_preprocess"), timeout_s=_call_timeout())


def ocr_factory(psm: int, preprocess: str | None) -> OCREngine:
    """A differently configured reading for recovery action R2."""
    return TesseractEngine(psm=psm, name=f"tesseract_psm{psm}", preprocess=preprocess, timeout_s=_call_timeout())


@lru_cache
def get_runner() -> JobRunner:
    cfg = load_yaml_config()
    deps = WorkflowDeps(factory=get_factory(), store=get_store(), ocr=get_ocr(), ocr_alt=get_ocr_alt(), extractor=get_extractor(),
                        provider=get_provider(), validator_cfg=ValidatorConfig.from_config(), ocr_factory=ocr_factory,
                        timeout_s=float(cfg.get("healing", {}).get("document_timeout_s", 120)),
                        stage_delay_s=float(cfg.get("jobs", {}).get("stage_delay_s", 0)))
    return JobRunner(deps, workers=int(cfg.get("jobs", {}).get("workers", 2)))
