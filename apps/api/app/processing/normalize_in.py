"""Indian-format normalisers (FR-EXT-5): ₹, lakh/crore grouping, DD/MM/YYYY. Pure functions; never invent values."""
from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation

_CURRENCY_MARKS = [("₹", "INR"), ("rs.", "INR"), ("rs ", "INR"), ("inr", "INR"), ("$", "USD"), ("usd", "USD"), ("€", "EUR"), ("eur", "EUR"), ("£", "GBP"), ("gbp", "GBP")]
_MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}


def detect_currency(text: str) -> str | None:
    t = text.lower()
    for mark, code in _CURRENCY_MARKS:
        if mark in t:
            return code
    return None


def parse_amount(raw: str | None) -> Decimal | None:
    """Parse '₹1,25,000.00', '25,000.00', '1.234,56' (when unambiguous) into a Decimal; None if not an amount."""
    if raw is None:
        return None
    s = re.sub(r"(?i)(rs\.?|inr|usd|eur|gbp|[₹$€£])", "", raw).strip()
    s = s.replace(" ", "")
    if not s or not re.fullmatch(r"-?[\d.,]+", s):
        return None
    neg = s.startswith("-")
    s = s.lstrip("-")
    dec: str | None
    if "," in s and "." in s:
        dec = "," if s.rfind(",") > s.rfind(".") else "."
    elif "," in s:
        # Lone comma: decimal only when exactly 1-2 digits follow it AND it is the only comma.
        tail = s.split(",")[-1]
        dec = "," if s.count(",") == 1 and len(tail) in (1, 2) else None
    elif "." in s:
        dec = "." if s.count(".") == 1 else None  # a single dot is decimal; repeated dots are thousands separators
    else:
        dec = None
    if dec:
        whole, _, frac = s.rpartition(dec)
        whole = re.sub(r"[.,]", "", whole)
        s = f"{whole}.{frac}"
    else:
        s = re.sub(r"[.,]", "", s)
    try:
        v = Decimal(s)
    except InvalidOperation:
        return None
    return -v if neg else v


def format_indian(value: Decimal | float | int, places: int = 2) -> str:
    """1250000.5 -> '12,50,000.50' (lakh/crore grouping)."""
    d = Decimal(str(value)).quantize(Decimal(1).scaleb(-places))
    sign = "-" if d < 0 else ""
    whole, _, frac = f"{abs(d):.{places}f}".partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts: list[str] = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ",".join([*parts, tail])
    return f"{sign}{whole}.{frac}" if places else f"{sign}{whole}"


def parse_date(raw: str | None) -> str | None:
    """Return an ISO date string or None. Numeric forms are read as DD/MM/YYYY (India default)."""
    if raw is None:
        return None
    s = raw.strip().replace(",", " ")
    s = re.sub(r"\s+", " ", s)
    try:
        m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
        if m:
            return date(int(m[1]), int(m[2]), int(m[3])).isoformat()
        m = re.fullmatch(r"(\d{1,2})[-/. ](\d{1,2})[-/. ](\d{2,4})", s)
        if m:
            y = int(m[3]) + (2000 if len(m[3]) == 2 else 0)
            return date(y, int(m[2]), int(m[1])).isoformat()
        m = re.fullmatch(r"(\d{1,2}) ?([A-Za-z]{3,9})\.? (\d{2,4})", s)
        if m and m[2][:3].lower() in _MONTHS:
            y = int(m[3]) + (2000 if len(m[3]) == 2 else 0)
            return date(y, _MONTHS[m[2][:3].lower()], int(m[1])).isoformat()
        m = re.fullmatch(r"([A-Za-z]{3,9})\.? (\d{1,2}) (\d{4})", s)
        if m and m[1][:3].lower() in _MONTHS:
            return date(int(m[3]), _MONTHS[m[1][:3].lower()], int(m[2])).isoformat()
    except ValueError:
        return None
    return None


def normalize_vendor(raw: str | None) -> str | None:
    if raw is None:
        return None
    s = re.sub(r"\s+", " ", raw).strip(" \t\n.,:;-|")
    return s or None


def amount_norm(raw: str | None, currency: str | None) -> dict[str, str | None] | None:
    v = parse_amount(raw)
    if v is None:
        return None
    return {"amount": f"{v:.2f}", "currency": currency}  # never default a currency (FR-NI)
