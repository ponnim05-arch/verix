from __future__ import annotations

import re
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from app.validators.base import FieldView, ValidationContext, VerifierResult

AMOUNT_KEYS = {"subtotal", "tax", "discount", "total", "unit_price", "amount"}
GSTIN_RE = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z][A-Z\d]Z[A-Z\d]$")
GSTIN_TOKEN_RE = re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][A-Z\d]Z[A-Z\d]\b", re.I)


def number_of(fv: FieldView) -> Decimal | None:
    n = fv.value_norm
    if not n:
        return None
    raw = n.get("amount") if n.get("amount") is not None else n.get("number")
    try:
        return Decimal(str(raw)) if raw is not None else None
    except InvalidOperation:
        return None


def decimal_mark(raw: str) -> str | None:
    """The decimal mark a printed amount uses ('.' or ','), or None when it has no fraction part to tell."""
    if re.search(r"\.\d{1,2}$", raw.strip()):
        return "."
    if re.search(r",\d{1,2}$", raw.strip()) and "." not in raw:
        return ","
    return None


def well_formed_number(raw: str) -> bool:
    """A printed number has no stray leading zeros: '00', '000' or '007' are fragments of a smeared figure, not amounts."""
    digits = re.sub(r"(?i)(rs\.?|inr|usd|eur|gbp|[₹$€£\s-])", "", raw)
    whole = re.split(r"[.,](?=\d{1,2}$)", digits)[0].replace(",", "").replace(".", "")
    return not (len(whole) > 1 and whole.startswith("0"))


class SchemaVerifier:
    name, hard = "schema", True

    def run(self, ctx: ValidationContext) -> dict[str, VerifierResult]:
        out: dict[str, VerifierResult] = {}
        for f in ctx.fields:
            if f.value_raw is None:
                continue
            ok, detail = self._check(f, ctx)
            out[f.field_id] = VerifierResult(self.name, "pass" if ok else "fail", detail)
        return out

    def _check(self, f: FieldView, ctx: ValidationContext) -> tuple[bool, str | None]:
        cfg, raw, k = ctx.config, f.value_raw or "", f.key
        if f.bbox is not None:
            x0, y0, x1, y1 = f.bbox
            if min(x0, y0) <= cfg.edge_margin or max(x1, y1) >= 1 - cfg.edge_margin:  # clipped text reads as a shorter, plausible-looking value
                return False, "The value touches the page edge, so it may be cut off."
        if k in AMOUNT_KEYS:
            n = number_of(f)
            if n is None or not well_formed_number(raw):
                return False, "Could not be read as an amount."
            if n < 0 or n > Decimal(str(cfg.amount_max)):
                return False, "Amount is outside the plausible range."
            mark = decimal_mark(raw)
            others = [decimal_mark(o.value_raw or "") for o in ctx.fields if o.key in AMOUNT_KEYS and o.field_id != f.field_id and o.value_raw]
            seen = {m for m in others if m}
            if mark is not None and seen and mark not in seen:  # one document uses one decimal mark: a different one is a misread '.' or ','
                return False, "Uses a different decimal mark from the other amounts on the page."
            return True, None
        if k == "qty":
            n = number_of(f)
            if n is None or n <= 0 or not well_formed_number(raw):
                return False, "Quantity must be a number above zero."
            return True, None
        if k == "invoice_date":
            iso = (f.value_norm or {}).get("date")
            try:
                d = date.fromisoformat(str(iso))
            except ValueError:
                return False, "Could not be read as a date."
            if d.year < cfg.date_min_year or d > ctx.today + timedelta(days=cfg.date_max_future_days):
                return False, "Date is outside the plausible range."
            return True, None
        if k == "currency":
            code = (f.value_norm or {}).get("code")
            return (True, None) if isinstance(code, str) and re.fullmatch(r"[A-Z]{3}", code) else (False, "Not a recognised currency code.")
        if k == "invoice_number":
            return (True, None) if 1 <= len(raw) <= 40 and re.search(r"[A-Za-z0-9]", raw) else (False, "Not a plausible invoice number.")
        if k == "customer_gstin":
            return (True, None) if GSTIN_RE.match(raw) else (False, "Not in the 15-character GSTIN format.")
        if k in ("vendor", "customer_name", "description"):
            if len(raw) > 160 or len(re.findall(r"[A-Za-z]", raw)) < 2:
                return False, "Does not look like a name."
            if GSTIN_TOKEN_RE.search(raw):  # the text of another field (a tax id) was picked up as a name
                return False, "Looks like a GSTIN, not a name."
            if not re.fullmatch(r"[\w .,&'/()#:+\-]+", raw):  # stray symbols such as '!' or '|' inside words are typical of a misread glyph
                return False, "Contains characters that are unlikely in a name, so it may be misread."
            return True, None
        return True, None
