"""Optional India-specific checks (SHOULD, behind config flags)."""
from __future__ import annotations

from decimal import Decimal

from app.validators.base import ValidationContext, VerifierResult
from app.validators.schema import GSTIN_RE, number_of

CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def gstin_checksum_ok(gstin: str) -> bool:
    g = gstin.strip().upper()
    if not GSTIN_RE.match(g):
        return False
    total = 0
    for i, ch in enumerate(g[:14]):
        v = CHARS.index(ch) * (1 if i % 2 == 0 else 2)
        total += v // 36 + v % 36
    return CHARS[(36 - total % 36) % 36] == g[14]


class GstinVerifier:
    name, hard = "gstin", False

    def run(self, ctx: ValidationContext) -> dict[str, VerifierResult]:
        f = ctx.header("customer_gstin")
        if not ctx.config.gstin_enabled or f is None or f.value_raw is None:
            return {}
        ok = gstin_checksum_ok(f.value_raw)
        return {f.field_id: VerifierResult(self.name, "pass" if ok else "fail", "GSTIN format and checksum are valid." if ok else "GSTIN checksum is invalid.")}


class GstConsistencyVerifier:
    """Advisory: the tax total should equal a standard GST slab applied to the taxable value."""
    name, hard = "gst_consistency", False

    def run(self, ctx: ValidationContext) -> dict[str, VerifierResult]:
        tax, sub, disc = ctx.header("tax"), ctx.header("subtotal"), ctx.header("discount")
        if not ctx.config.gst_consistency_enabled or tax is None or sub is None:
            return {}
        t, s = number_of(tax), number_of(sub)
        d = number_of(disc) if disc else Decimal(0)
        if t is None or s is None or d is None or s - d <= 0:
            return {}
        rate = float(t / (s - d) * 100)
        near = min(ctx.config.gst_slabs_percent, key=lambda x: abs(x - rate))
        ok = abs(near - rate) <= ctx.config.gst_rate_tolerance_pp
        return {tax.field_id: VerifierResult(self.name, "pass" if ok else "fail",
                                             f"Tax is {rate:.2f}% of the taxable value, a standard slab." if ok else f"Tax is {rate:.2f}% of the taxable value, not a standard GST slab.", round(rate, 3))}
