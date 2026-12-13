"""Programmatic test documents (no binary fixtures committed). Invoices are drawn with Pillow so OCR can read them."""
from __future__ import annotations

import io

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W, H = 1240, 1754  # A4 @150dpi


def _f(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(BOLD if bold else FONT, size)


def draw_invoice(*, vendor: str = "Mehta Traders", number: str = "INV-2041", date: str = "14/03/2025",
                 customer: str | None = "Sharma Enterprises", cust_gstin: str | None = "27AAPFU0939F1ZV",
                 items: list[tuple[str, str, str, str]] | None = None, subtotal: str = "9,000.00", tax: str = "1,620.00",
                 total: str = "10,620.00", vendor_gstin: str = "29ABCDE1234F1Z5") -> Image.Image:
    items = items if items is not None else [("Steel bolts", "10", "300.00", "3,000.00"), ("Copper wire", "20", "300.00", "6,000.00")]
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    d.text((80, 70), vendor, font=_f(54, True), fill="black")
    d.text((80, 150), f"GSTIN: {vendor_gstin}", font=_f(26), fill="black")
    d.text((80, 220), "TAX INVOICE", font=_f(34, True), fill="black")
    d.text((80, 290), f"Invoice No: {number}", font=_f(30), fill="black")
    d.text((80, 340), f"Date: {date}", font=_f(30), fill="black")
    if customer:
        d.text((80, 420), "Bill To:", font=_f(28, True), fill="black")
        d.text((80, 465), customer, font=_f(30), fill="black")
    d.text((80, 520), "Customer GSTIN:", font=_f(26), fill="black")
    if cust_gstin:
        d.text((420, 520), cust_gstin, font=_f(26), fill="black")
    d.text((80, 620), "Description", font=_f(28, True), fill="black")
    d.text((620, 620), "Qty", font=_f(28, True), fill="black")
    d.text((780, 620), "Rate", font=_f(28, True), fill="black")
    d.text((1000, 620), "Amount", font=_f(28, True), fill="black")
    y = 680
    for desc, qty, rate, amt in items:
        d.text((80, y), desc, font=_f(28), fill="black")
        d.text((620, y), qty, font=_f(28), fill="black")
        d.text((780, y), rate, font=_f(28), fill="black")
        d.text((1000, y), amt, font=_f(28), fill="black")
        y += 55
    y += 40
    d.text((700, y), "Subtotal", font=_f(28), fill="black")
    d.text((1000, y), subtotal, font=_f(28), fill="black")
    d.text((700, y + 55), "GST 18%", font=_f(28), fill="black")
    d.text((1000, y + 55), tax, font=_f(28), fill="black")
    d.text((700, y + 120), "Total", font=_f(30, True), fill="black")
    d.text((1000, y + 120), total, font=_f(30, True), fill="black")
    return im


def to_png(im: Image.Image) -> bytes:
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def to_jpeg(im: Image.Image, q: int = 90) -> bytes:
    b = io.BytesIO()
    im.save(b, "JPEG", quality=q)
    return b.getvalue()


def blur(im: Image.Image, radius: float = 4.0) -> Image.Image:
    return im.filter(ImageFilter.GaussianBlur(radius))


def to_scanned_pdf(im: Image.Image) -> bytes:
    """Image-only PDF (no text layer)."""
    b = io.BytesIO()
    im.save(b, "PDF", resolution=150)
    return b.getvalue()


def to_text_pdf(lines: list[str]) -> bytes:
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page()
    y = 72
    for ln in lines:
        page.insert_text((72, y), ln, fontsize=12)
        y += 22
    out = doc.tobytes()
    doc.close()
    return bytes(out)
