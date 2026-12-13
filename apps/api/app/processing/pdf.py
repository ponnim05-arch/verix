"""PDF text-layer detection, word boxes and page rendering (FR-ING-2, TRD 9.3). PyMuPDF is the primary extractor."""
from __future__ import annotations

import io
from dataclasses import dataclass

import pymupdf
from PIL import Image, ImageOps

from app.processing.types import Word

PRINTABLE_EXTRA = set(" .,;:-_/\\()[]{}%&@#*+=<>!?'\"$₹€£|~^`")


@dataclass(frozen=True)
class TextLayerInfo:
    has_text: bool
    chars_per_page: float
    garbage_ratio: float


def garbage_ratio(text: str) -> float:
    """Share of characters that are replacement/private-use/control or non-printing symbols."""
    chars = [c for c in text if not c.isspace()]
    if not chars:
        return 0.0
    bad = sum(1 for c in chars if c == "�" or 0xE000 <= ord(c) <= 0xF8FF or (ord(c) < 32) or
              not (c.isalnum() or c in PRINTABLE_EXTRA))
    return bad / len(chars)


def analyze_text_layer(data: bytes, min_chars_per_page: int = 40) -> TextLayerInfo:
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        texts = [p.get_text() for p in doc]
    total = sum(len(t.strip()) for t in texts)
    cpp = total / max(len(texts), 1)
    return TextLayerInfo(has_text=cpp >= min_chars_per_page, chars_per_page=cpp, garbage_ratio=garbage_ratio("".join(texts)))


def extract_words(data: bytes, page_no: int) -> list[Word]:
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        page = doc[page_no - 1]
        w, h = page.rect.width, page.rect.height
        out = []
        for x0, y0, x1, y1, text, *_ in page.get_text("words"):
            out.append(Word(text=text, bbox=(round(x0 / w, 5), round(y0 / h, 5), round(x1 / w, 5), round(y1 / h, 5)), conf=1.0))
        return out


def render_pages(data: bytes, dpi: int = 200) -> list[tuple[bytes, int, int]]:
    """Render every page to PNG at the given DPI (200-300 per TRD 2)."""
    out: list[tuple[bytes, int, int]] = []
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        for page in doc:
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            out.append((pix.tobytes("png"), pix.width, pix.height))
    return out


def image_to_png(data: bytes) -> tuple[bytes, int, int]:
    """Normalise an uploaded image to an upright RGB PNG (phone-photo auto-rotation via EXIF)."""
    with Image.open(io.BytesIO(data)) as src:
        im = ImageOps.exif_transpose(src).convert("RGB")
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        return buf.getvalue(), im.width, im.height
