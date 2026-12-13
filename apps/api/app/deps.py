"""Dependency wiring. Engines and providers are chosen by configuration only (NFR-11); tests override these."""
from __future__ import annotations

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy.orm import Session

from app.config import get_settings, load_yaml_config
from app.db.session import session_factory
from app.processing.extract import Extractor, LLMExtractor, RuleExtractor
from app.processing.ocr_base import OCREngine
from app.processing.ocr_tesseract import TesseractEngine
from app.providers import build_provider
from app.providers.llm_base import LLMProvider
from app.storage import FileStore, LocalFileStore


def get_db() -> Iterator[Session]:
    with session_factory()() as s:
        yield s


@lru_cache
def get_store() -> FileStore:
    return LocalFileStore(get_settings().storage_dir)


@lru_cache
def get_provider() -> LLMProvider:
    return build_provider()


@lru_cache
def get_ocr() -> OCREngine:
    return TesseractEngine(psm=int(load_yaml_config().get("ocr", {}).get("psm", 6)))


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
    return TesseractEngine(psm=int(ocr.get("secondary_psm", 4)), name="tesseract_alt", preprocess=ocr.get("secondary_preprocess"))
