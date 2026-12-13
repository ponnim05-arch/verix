"""Comparing an extracted value with the ground truth. Independent of the application's own normalisers, so a normalisation bug
in the app cannot hide behind the same bug in the scorer."""
from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

AMOUNT_KEYS = {"subtotal", "tax", "discount", "total", "unit_price", "amount"}
DATE_FORMATS = ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d.%m.%Y", "%d %b %Y", "%d %B %Y")


def _amount(raw: str) -> str | None:
    s = re.sub(r"[^\d.\-]", "", raw.replace(",", ""))
    try:
        return f"{Decimal(s).quantize(Decimal('0.01'))}"
    except (InvalidOperation, ValueError):
        return None


def _date(raw: str) -> str | None:
    s = raw.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def canon(key: str, raw: str | None) -> str | None:
    """A comparable form of a value; None means there is no value. An unparseable value keeps a marked raw form so it never equals a truth."""
    if raw is None or not raw.strip():
        return None
    if key in AMOUNT_KEYS:
        return _amount(raw) or f"?{raw.strip()}"
    if key == "qty":
        try:
            return f"{Decimal(raw.replace(',', '').strip()).normalize():f}"
        except InvalidOperation:
            return f"?{raw.strip()}"
    if key == "invoice_date":
        return _date(raw) or f"?{raw.strip()}"
    if key in {"customer_gstin", "invoice_number"}:
        return re.sub(r"\s+", "", raw).upper()
    return re.sub(r"\s+", " ", raw).strip().strip(".,;:").casefold()  # names and descriptions


def truth_slots(truth: dict[str, object]) -> dict[str, str | None]:
    """Canonical truth by slot: header keys as `total`, line-item cells as `li1.amount` (rows are numbered from 1)."""
    out: dict[str, str | None] = {}
    header = truth["header"]
    assert isinstance(header, dict)
    for k, v in header.items():
        out[k] = canon(k, v)
    items = truth["line_items"]
    assert isinstance(items, list)
    for i, row in enumerate(items, 1):
        for k, v in row.items():
            out[f"li{i}.{k}"] = canon(k, v)
    return out


def slot_key(key: str, row_no: int | None) -> str:
    return key if row_no is None else f"li{row_no}.{key}"


def base_key(slot: str) -> str:
    head, _, rest = slot.partition(".")
    return rest if rest and re.fullmatch(r"(li|x)\d+", head) else slot
