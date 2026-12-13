"""Build validation contexts from plain values, with words laid out so grounding has something to find."""
from __future__ import annotations

from datetime import date

from app.processing.types import Word
from app.services.pipeline import norm_value
from app.validators.base import FieldView, ValidationContext, ValidatorConfig

HEADER_ORDER = ["vendor", "customer_name", "customer_gstin", "invoice_number", "invoice_date", "currency", "subtotal", "tax", "discount", "total"]


def make_ctx(header: dict[str, str | None], items: list[tuple[str, str, str, str]] | None = None, *, currency: str | None = None,
             alt: bool = True, cfg: ValidatorConfig | None = None, alt_override: dict[str, str] | None = None) -> ValidationContext:
    fields: list[FieldView] = []
    words: list[Word] = []
    alt_words: list[Word] = []
    y = 0.05

    def add(fid: str, key: str, row: int | None, raw: str | None) -> None:
        nonlocal y
        if raw is None:
            fields.append(FieldView(fid, key, row, None, None, None, None))
            return
        bbox = (0.1, y, 0.1 + 0.02 * len(raw), y + 0.02)
        words.append(Word(raw, bbox))
        shown = (alt_override or {}).get(fid, raw)
        alt_words.append(Word(shown, bbox))
        fields.append(FieldView(fid, key, row, raw, norm_value(key, raw, currency), 1, bbox))
        y += 0.03

    for k in HEADER_ORDER:
        if k in header:
            add(f"d:{k}", k, None, header[k])
    for i, (desc, q, u, a) in enumerate(items or [], start=1):
        for k, v in (("description", desc), ("qty", q), ("unit_price", u), ("amount", a)):
            add(f"d:li{i}:{k}", k, i, v)
    return ValidationContext("invoice", tuple(fields), {1: tuple(words)}, {1: tuple(alt_words)} if alt else {}, cfg or ValidatorConfig(), date(2026, 12, 13))


GOOD = {"vendor": "Mehta Traders", "invoice_number": "INV-2041", "invoice_date": "14/03/2025", "currency": "INR",
        "subtotal": "9000.00", "tax": "1620.00", "total": "10620.00"}
GOOD_ITEMS = [("Steel bolts", "10", "300.00", "3000.00"), ("Copper wire", "20", "300.00", "6000.00")]
