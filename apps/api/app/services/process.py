"""The synchronous pipeline: ingest happened earlier; classify -> OCR -> extract -> validate -> gate.
P6 replaces this call with the LangGraph workflow; the stage functions stay the same."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.models import Document
from app.processing.extract import Extractor
from app.processing.ocr_base import OCREngine
from app.providers.llm_base import LLMProvider
from app.services.pipeline import run_extraction
from app.services.verify import verify_document
from app.storage import FileStore


def process(session: Session, store: FileStore, doc_id: str, *, ocr: OCREngine, ocr_alt: OCREngine, extractor: Extractor,
            provider: LLMProvider | None = None) -> Document:
    run_extraction(session, store, doc_id, ocr=ocr, extractor=extractor, provider=provider)
    return verify_document(session, store, doc_id, ocr_alt=ocr_alt)
