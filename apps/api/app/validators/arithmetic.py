"""Arithmetic consistency. Returns results only; it holds no reference to any store and never alters a value (invariant 4)."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.validators.base import ValidationContext, VerifierResult
from app.validators.schema import number_of


@dataclass(frozen=True)
class Equation:
    text: str
    involved: tuple[str, ...]  # field ids
    ok: bool


class ArithmeticVerifier:
    name, hard = "arithmetic", True

    def equations(self, ctx: ValidationContext) -> list[Equation]:
        tol = Decimal(str(ctx.config.arithmetic_tolerance))
        eqs: list[Equation] = []
        rows = ctx.rows()
        amounts = []
        for r in sorted(rows):
            c = rows[r]
            q, u, a = (number_of(c[k]) if k in c else None for k in ("qty", "unit_price", "amount"))
            if q is not None and u is not None and a is not None and not (q * u == 0 and a == 0):  # 0 = 0 supports nothing
                row_ids = (c["qty"].field_id, c["unit_price"].field_id, c["amount"].field_id)
                eqs.append(Equation(f"item {r}: {q} × {u} = {q * u:.2f}, amount reads {a}", row_ids, abs(q * u - a) <= tol))
            amounts.append(number_of(c["amount"]) if "amount" in c else None)
        # A field whose value is absent from the page is simply not part of the equation.
        sub, tax, disc, tot = (h if (h := ctx.header(k)) is not None and h.value_raw is not None else None for k in ("subtotal", "tax", "discount", "total"))
        s, t, d, g = (number_of(x) if x else None for x in (sub, tax, disc, tot))
        if rows and sub is not None and s is not None and all(a is not None for a in amounts):
            sum_ids = tuple(rows[r]["amount"].field_id for r in sorted(rows)) + (sub.field_id,)
            total_lines = sum((a for a in amounts if a is not None), Decimal(0))
            eqs.append(Equation(f"line amounts add to {total_lines:.2f}, subtotal reads {s}", sum_ids, abs(total_lines - s) <= tol))
        if sub is not None and tot is not None and s is not None and g is not None and (tax is None or t is not None) and (disc is None or d is not None):
            # A tax or discount line that is absent from the page contributes nothing to this check only; nothing is stored.
            expected = s + (t or Decimal(0)) - (d or Decimal(0))
            tot_ids = tuple(x.field_id for x in (sub, tax, disc, tot) if x is not None)
            eqs.append(Equation(f"subtotal + tax − discount = {expected:.2f}, total reads {g}", tot_ids, abs(expected - g) <= tol))
        return eqs

    def run(self, ctx: ValidationContext) -> dict[str, VerifierResult]:
        eqs = self.equations(ctx)
        passing = {i for e in eqs if e.ok for i in e.involved}
        out: dict[str, VerifierResult] = {}
        for e in eqs:
            if e.ok:
                for fid in e.involved:
                    out.setdefault(fid, VerifierResult(self.name, "pass", e.text))
        for e in eqs:
            if e.ok:
                continue
            # Blame fields that no passing equation supports. If every involved field is supported elsewhere the conflict
            # cannot be localised (e.g. a dropped line item), so all of them are flagged rather than any being trusted.
            blamed = [fid for fid in e.involved if fid not in passing] or list(e.involved)
            for fid in blamed:
                out[fid] = VerifierResult(self.name, "fail", "Does not add up: " + e.text)
        return out
