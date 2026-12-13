"""Synthetic invoices with ground truth known by construction.

Every document is drawn from a seed, so the printed values ARE the ground truth: no labelling step, no label noise. The pages are
rendered by `app.faults.sample.draw_invoice` and are always labelled synthetic. They are a controlled test bed for the healing
machinery, not a substitute for real scans: results on them say nothing about accuracy on real documents (ASSUMPTIONS A11).
"""
from __future__ import annotations

import io
import random
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.faults.sample import draw_invoice
from app.validators.gst import CHARS, gstin_checksum_ok

GENERATOR_VERSION = "synth-invoice-1"
VENDORS = ("Mehta Traders", "Kapoor Industries", "Iyer Supplies", "Banerjee Hardware", "Nair Electricals", "Gupta Packaging", "Reddy Textiles",
           "Joshi Stationers", "Malhotra Foods", "Chawla Tools", "Pillai Chemicals", "Saxena Plastics")
CUSTOMERS = ("Sharma Enterprises", "Verma Brothers", "Desai Associates", "Rao Constructions", "Khan Logistics", "Bose Retail", "Patel Engineering", "Singh Motors")
ITEMS = ("Steel bolts", "Copper wire", "Cotton fabric", "Paper rolls", "Plastic crates", "Light bulbs", "Rubber seals", "Paint tins", "Glass jars", "Wood planks")
TAX_PERCENT = 18  # the page prints "GST 18%"
PAN_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"


def _money(d: Decimal) -> str:
    return f"{d:,.2f}"


def make_gstin(rng: random.Random) -> str:
    base = f"{rng.randint(1, 37):02d}" + "".join(rng.choice(PAN_LETTERS) for _ in range(5)) + f"{rng.randint(0, 9999):04d}" + rng.choice(PAN_LETTERS) + "1Z"
    for ch in CHARS:
        if gstin_checksum_ok(base + ch):
            return base + ch
    raise AssertionError("no checksum character found")  # pragma: no cover


@dataclass(frozen=True)
class InvoiceSpec:
    vendor: str
    vendor_gstin: str
    number: str
    date_printed: str
    customer: str
    customer_gstin: str
    items: tuple[tuple[str, str, str, str], ...]  # description, qty, rate, amount (as printed)
    subtotal: str
    tax: str
    total: str

    def truth(self) -> dict[str, Any]:
        """What a perfect extraction returns. `None` means the page does not print the field (currency, discount): extracting a value is an invention."""
        return {
            "header": {"vendor": self.vendor, "customer_name": self.customer, "customer_gstin": self.customer_gstin, "invoice_number": self.number,
                       "invoice_date": self.date_printed, "currency": None, "subtotal": self.subtotal, "tax": self.tax, "discount": None, "total": self.total},
            "line_items": [{"description": d, "qty": q, "unit_price": r, "amount": a} for d, q, r, a in self.items],
        }


def make_spec(content_seed: int) -> InvoiceSpec:
    rng = random.Random(content_seed)
    n = rng.randint(1, 4)
    items, subtotal = [], Decimal("0")
    for desc in rng.sample(ITEMS, n):
        qty = rng.randint(1, 40)
        rate = (Decimal(rng.randint(50, 4000)) + Decimal(rng.choice((0, 25, 50, 75)) ) / 100).quantize(Decimal("0.01"))
        amount = (qty * rate).quantize(Decimal("0.01"))
        subtotal += amount
        items.append((desc, str(qty), _money(rate), _money(amount)))
    tax = (subtotal * TAX_PERCENT / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    d = date(2023, 1, 1) + timedelta(days=rng.randint(0, 3 * 365))
    return InvoiceSpec(vendor=rng.choice(VENDORS), vendor_gstin=make_gstin(rng), number=f"INV-{rng.randint(1000, 9999)}", date_printed=d.strftime("%d/%m/%Y"),
                       customer=rng.choice(CUSTOMERS), customer_gstin=make_gstin(rng), items=tuple(items), subtotal=_money(subtotal), tax=_money(tax),
                       total=_money(subtotal + tax))


def render_png(spec: InvoiceSpec) -> bytes:
    im = draw_invoice(vendor=spec.vendor, number=spec.number, date=spec.date_printed, customer=spec.customer, cust_gstin=spec.customer_gstin,
                      items=list(spec.items), subtotal=spec.subtotal, tax=spec.tax, total=spec.total, vendor_gstin=spec.vendor_gstin)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()
