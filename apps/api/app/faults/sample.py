"""A synthetic sample invoice for the live demo. It is drawn here, not copied from anyone, and is always labelled "Sample data"."""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont

FONTS = ("DejaVuSans.ttf", "LiberationSans-Regular.ttf", "FreeSans.ttf")
BOLD_FONTS = ("DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf", "FreeSansBold.ttf")
W, H = 1240, 1754  # A4 @150dpi


def _f(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for name in BOLD_FONTS if bold else FONTS:  # resolved by name from the system font directories
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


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
