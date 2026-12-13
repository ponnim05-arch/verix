"""Programmatic test documents (no binary fixtures committed). Invoices are drawn with Pillow so OCR can read them."""
from __future__ import annotations

import io

from PIL import Image, ImageFilter

from app.faults.sample import draw_invoice

__all__ = ["draw_invoice", "blur", "to_jpeg", "to_png", "to_scanned_pdf", "to_text_pdf"]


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
