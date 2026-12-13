"""Rule extraction over OCR'd, programmatically drawn invoices. Absent values must stay None (FR-NI)."""
from __future__ import annotations

import shutil

import pytest
from fixtures_gen import draw_invoice, to_png

from app.processing.extract import RuleExtractor
from app.processing.ocr_tesseract import TesseractEngine

pytestmark = pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract not installed")


def _extract(**kw: object) -> dict[str, str | None]:
    words = TesseractEngine().read(to_png(draw_invoice(**kw))).words  # type: ignore[arg-type]
    ex = RuleExtractor().extract(words, "invoice")
    return {k: v.value for k, v in ex.fields.items()}


def test_clean_invoice_fields() -> None:
    f = _extract()
    assert f["vendor"] == "Mehta Traders"
    assert f["invoice_number"] == "INV-2041"
    assert f["invoice_date"] == "14/03/2025"
    assert f["subtotal"] == "9,000.00" and f["tax"] == "1,620.00" and f["total"] == "10,620.00"
    assert f["customer_name"] == "Sharma Enterprises"
    assert f["customer_gstin"] == "27AAPFU0939F1ZV"


def test_blank_customer_gstin_is_none_not_vendor_gstin() -> None:
    f = _extract(cust_gstin=None)
    assert f["customer_gstin"] is None  # the vendor's GSTIN must never be borrowed


def test_absent_customer_is_none() -> None:
    assert _extract(customer=None)["customer_name"] is None


def test_currency_never_defaulted() -> None:
    assert _extract()["currency"] is None  # no symbol or label on the page


def test_line_items_parsed() -> None:
    words = TesseractEngine().read(to_png(draw_invoice())).words
    ex = RuleExtractor().extract(words, "invoice")
    assert [r["description"].value for r in ex.line_items] == ["Steel bolts", "Copper wire"]
    assert [r["amount"].value for r in ex.line_items] == ["3,000.00", "6,000.00"]
    assert ex.line_items[0]["qty"].value == "10" and ex.line_items[0]["unit_price"].value == "300.00"


def test_receipt_skips_invoice_only_fields() -> None:
    words = TesseractEngine().read(to_png(draw_invoice())).words
    ex = RuleExtractor().extract(words, "receipt")
    assert "customer_gstin" not in ex.fields and "customer_name" not in ex.fields


def test_vendor_is_never_taken_from_the_buyer_block() -> None:
    """When the header is unreadable, the line after 'Bill To' is the customer, not a fallback vendor (FR-NI)."""
    from app.processing.types import Word

    def line(y: float, *texts: str) -> list[Word]:
        return [Word(t, (0.1 + 0.15 * i, y, 0.2 + 0.15 * i, y + 0.02), 0.9) for i, t in enumerate(texts)]

    words = line(0.10, "Invoice", "No:", "INV-1001") + line(0.14, "Bill", "To:") + line(0.18, "Desai", "Associates")
    assert RuleExtractor().extract(words, "invoice").fields["vendor"].value is None
