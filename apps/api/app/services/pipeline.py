"""Ingestion and extraction pipeline (TRD 8-9). Every output carries provenance (FR-PROV); nothing is invented (FR-NI).

Stages here: uploaded -> classification -> ocr -> extraction. Verification and recovery arrive in P5-P7, so
extracted values are stored as `unverified`; a value that is not on the page is `unresolved` with a reason.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import PurePosixPath
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import load_yaml_config
from app.db.models import Candidate, Document, Field, Page, ProcessingRun
from app.processing import normalize_in as N
from app.processing.align_bbox import align
from app.processing.classify import classify
from app.processing.extract import CELL_LABELS, FIELD_DEFS, INVOICE_ONLY, Extractor, RawExtraction, RawField, span_bbox
from app.processing.ingest import inspect_upload
from app.processing.lines import group_lines
from app.processing.ocr_base import OCREngine
from app.processing.pdf import analyze_text_layer, extract_words, image_to_png, render_pages
from app.processing.types import Word
from app.providers.llm_base import LLMProvider
from app.storage import FileStore, sha256_hex

AMOUNT_KEYS = {"subtotal", "tax", "discount", "total", "unit_price", "amount"}
EXT = {"pdf": "pdf", "jpeg": "jpg", "png": "png"}
NOT_FOUND = "Not found on the page."


def _now() -> datetime:
    return datetime.now(UTC)


def locate(rf: RawField | None, value: str, words: list[Word]) -> tuple[tuple[float, float, float, float] | None, float | None]:
    """Where a value sits on the page and how confidently its words were read: the extractor's own source words when it knows them,
    otherwise the value is aligned back to the page words. No match gives no bbox, never a guessed one."""
    bbox = span_bbox(rf.words) if rf and rf.words else None
    conf = sum(w.conf for w in rf.words) / len(rf.words) if rf and rf.words else None
    if bbox is None:
        a = align(value, words)
        bbox = a.bbox
        conf = sum(w.conf for w in a.words) / len(a.words) if a.words else None
    return bbox, conf


def get_limits() -> tuple[int, int]:
    lim = load_yaml_config().get("limits", {})
    return int(lim.get("max_file_mb", 20)) * 1024 * 1024, int(lim.get("max_pages", 20))


def safe_filename(name: str) -> str:
    base = PurePosixPath(name.replace("\\", "/")).name.strip()
    return base[:200] or "document"


# ---- ingestion -------------------------------------------------------------------
def ingest_document(session: Session, store: FileStore, data: bytes, filename: str, *, category: str | None = None) -> Document:
    """Validate by content, store the original (immutable) and the rendered page images, create rows."""
    max_bytes, max_pages = get_limits()
    info = inspect_upload(data, max_bytes=max_bytes, max_pages=max_pages)
    doc_id = "doc_" + uuid.uuid4().hex[:8]
    original_key = f"documents/{doc_id}/original.{EXT[info.kind]}"
    store.put(original_key, data)
    has_text = False
    if info.kind == "pdf":
        has_text = analyze_text_layer(data).has_text
        rendered = render_pages(data)
    else:
        rendered = [image_to_png(data)]
    doc = Document(id=doc_id, filename=safe_filename(filename), mime=info.mime, sha256=sha256_hex(data), storage_path=original_key,
                   category=category or "other", category_source="user" if category else "auto", status="needs_review",
                   page_count=info.page_count, has_text_layer=has_text, is_sample=False, uploaded_at=_now())
    session.add(doc)
    for n, (png, w, h) in enumerate(rendered, start=1):
        key = f"documents/{doc_id}/pages/{n}.png"
        store.put(key, png)
        doc.pages.append(Page(page_no=n, image_path=key, width=w, height=h))
    session.commit()
    return doc


# ---- extraction ------------------------------------------------------------------
@dataclass
class PageWords:
    page_no: int
    words: list[Word]
    tool: str
    tool_version: str
    mean_conf: float


def _read_words(store: FileStore, doc: Document, page: Page, ocr: OCREngine) -> PageWords:
    if doc.mime == "application/pdf" and doc.has_text_layer:
        words = extract_words(store.get(doc.storage_path), page.page_no)
        return PageWords(page.page_no, words, "pdf_text_layer", "pymupdf", 1.0 if words else 0.0)
    r = ocr.read(store.get(page.image_path))
    return PageWords(page.page_no, r.words, r.engine, r.version, r.mean_conf)


def norm_value(key: str, raw: str | None, currency: str | None) -> dict[str, Any] | None:
    if raw is None:
        return None
    if key in AMOUNT_KEYS:
        return N.amount_norm(raw, currency)
    if key == "qty":
        q = N.parse_amount(raw)
        return {"number": f"{q:f}"} if q is not None else None
    if key == "invoice_date":
        iso = N.parse_date(raw)
        return {"date": iso} if iso else None
    if key == "currency":
        cur = N.detect_currency(raw) or (raw.upper() if len(raw) == 3 and raw.isalpha() else None)
        return {"code": cur} if cur else None
    if key == "vendor":
        v = N.normalize_vendor(raw)
        return {"name": v} if v else None
    return None


def _page_words_from_runs(session: Session, doc: Document) -> list[PageWords]:
    out: list[PageWords] = []
    page_no = {p.id: p.page_no for p in doc.pages}
    for r in session.scalars(select(ProcessingRun).where(ProcessingRun.document_id == doc.id, ProcessingRun.stage == "ocr").order_by(ProcessingRun.id)):
        if (r.params or {}).get("role", "primary") != "primary" or r.page_id is None:
            continue
        words = [Word(w["t"], tuple(w["b"]), w["c"]) for w in (r.output or {}).get("words", [])]
        out.append(PageWords(page_no[r.page_id], words, r.tool, r.tool_version, float((r.params or {}).get("mean_conf", 0.0))))
    return sorted(out, key=lambda x: x.page_no)


def stage_ocr(session: Session, store: FileStore, doc_id: str, *, ocr: OCREngine) -> list[PageWords]:
    """Primary reading: PDF text layer or OCR, one ProcessingRun per page with the words kept for later stages. Idempotent."""
    doc = session.get(Document, doc_id)
    if doc is None:
        raise KeyError(doc_id)
    existing = _page_words_from_runs(session, doc)
    if existing:
        return existing
    out: list[PageWords] = []
    for p in sorted(doc.pages, key=lambda p: p.page_no):
        t0 = _now()
        pw = _read_words(store, doc, p, ocr)
        session.add(ProcessingRun(document_id=doc.id, page_id=p.id, stage="ocr", tool=pw.tool, tool_version=pw.tool_version,
                                  params={"role": "primary", "mean_conf": pw.mean_conf}, started_at=t0, ended_at=_now(), status="ok",
                                  output={"words": [{"t": w.text, "b": list(w.bbox), "c": w.conf} for w in pw.words]}))
        out.append(pw)
    session.commit()
    return out


def stage_classify(session: Session, doc_id: str, *, provider: LLMProvider | None = None) -> str:
    """Rules first; a model only when ambiguous, and never over a category the user chose."""
    doc = session.get(Document, doc_id)
    if doc is None:
        raise KeyError(doc_id)
    if doc.category_source == "user" or session.scalar(select(ProcessingRun.id).where(ProcessingRun.document_id == doc_id, ProcessingRun.stage == "classification").limit(1)):
        return doc.category
    pws = _page_words_from_runs(session, doc)
    text = "\n".join(ln.text for pw in pws for ln in group_lines(pw.words))
    first = sorted(doc.pages, key=lambda p: p.page_no)[0]
    t0 = _now()
    c = classify(text, aspect=first.width / first.height if first.height else None, provider=provider)
    doc.category = c.category
    session.add(ProcessingRun(document_id=doc.id, stage="classification", tool=f"classify_{c.source}", params={"score": c.score},
                              started_at=t0, ended_at=_now(), status="ok"))
    session.commit()
    return doc.category


def stage_extract(session: Session, store: FileStore, doc_id: str, *, extractor: Extractor) -> Document:
    """Extract fields from the persisted reading. Candidates are inserted; existing ones are never modified (append-only)."""
    doc = session.get(Document, doc_id)
    if doc is None:
        raise KeyError(doc_id)
    if session.scalar(select(Field.id).where(Field.document_id == doc_id).limit(1)):
        return doc  # already extracted; re-extraction goes through recovery, which appends candidates
    pages = sorted(doc.pages, key=lambda p: p.page_no)
    page_words = _page_words_from_runs(session, doc)
    if not page_words:
        raise RuntimeError("extract stage ran before the reading stage")
    words = [w for pw in page_words for w in pw.words] if len(page_words) == 1 else page_words[0].words
    image = store.get(pages[0].image_path)
    t0 = _now()
    raw: RawExtraction = extractor.extract(words, doc.category, image=image)
    ex_run = ProcessingRun(document_id=doc.id, page_id=pages[0].id, stage="extraction", tool=raw.method, tool_version=raw.model,
                           params={}, started_at=t0, ended_at=_now(), status="ok", cost_usd=raw.cost_usd, tokens_in=raw.tokens_in, tokens_out=raw.tokens_out)
    session.add(ex_run)
    session.flush()

    currency = None
    cf = raw.fields.get("currency")
    if cf and cf.value:
        currency = N.detect_currency(cf.value) or (cf.value.upper() if len(cf.value) == 3 and cf.value.isalpha() else None)

    def store_field(field_id: str, key: str, label: str, grp: str, row_no: int | None, rf: RawField | None) -> None:
        value = rf.value.strip() if rf and rf.value and rf.value.strip() else None
        field = Field(id=field_id, document_id=doc.id, key=key, label=label, grp=grp, row_no=row_no,
                      status="unverified" if value else "unresolved", unresolved_reason=None if value else NOT_FOUND)
        session.add(field)
        session.flush()
        if value is None:
            return
        bbox, conf = locate(rf, value, words)
        cand = Candidate(field_id=field.id, value_raw=value, value_norm=norm_value(key, value, currency), page_no=pages[0].page_no,
                         bbox=[round(x, 5) for x in bbox] if bbox else None, run_id=ex_run.id, method=f"{page_words[0].tool}+{raw.method}",
                         tool_version=page_words[0].tool_version, origin="extract",
                         heuristic_confidence=round(conf, 3) if conf is not None else None)
        session.add(cand)
        session.flush()
        field.current_candidate_id = cand.id

    for key, label, grp in FIELD_DEFS:
        if doc.category != "invoice" and key in INVOICE_ONLY:
            continue
        store_field(f"{doc.id}:{key}", key, label, grp, None, raw.fields.get(key))
    for i, row in enumerate(raw.line_items, start=1):
        for cell, label in CELL_LABELS.items():
            if cell in row:
                store_field(f"{doc.id}:li{i}:{cell}", cell, label, "line_items", i, row[cell])

    doc.status = "needs_review"  # nothing has passed the verification gate yet
    session.commit()
    return doc


def run_extraction(session: Session, store: FileStore, doc_id: str, *, ocr: OCREngine, extractor: Extractor,
                   provider: LLMProvider | None = None) -> Document:
    """All three stages in order (used by tests and by the non-graph path)."""
    stage_ocr(session, store, doc_id, ocr=ocr)
    stage_classify(session, doc_id, provider=provider)
    return stage_extract(session, store, doc_id, extractor=extractor)
