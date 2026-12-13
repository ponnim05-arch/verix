from __future__ import annotations

import io

import pytesseract
from PIL import Image, ImageFilter, ImageOps

from app.processing.types import OCRResult, Word


class TesseractEngine:
    """Secondary/primary OCR (see ASSUMPTIONS A1). `psm` varies the layout analysis for a second reading."""

    def __init__(self, psm: int = 6, lang: str = "eng", name: str = "tesseract", preprocess: str | None = None, timeout_s: float | None = None) -> None:
        self.psm, self.lang, self.name, self.preprocess = psm, lang, name, preprocess
        self.timeout_s = timeout_s or 0  # 0 = no limit; a call that exceeds it raises, which the workflow records as a tool failure (F4)

    @staticmethod
    def version() -> str:
        return str(pytesseract.get_tesseract_version())

    def read(self, png: bytes) -> OCRResult:
        with Image.open(io.BytesIO(png)) as src:
            im = src.convert("RGB")
            w, h = im.size
            if self.preprocess == "enhance":  # different pixels in, so errors are less correlated with the primary reading
                im = ImageOps.autocontrast(im.convert("L"), cutoff=1).resize((int(w * 1.5), int(h * 1.5)), Image.Resampling.LANCZOS)
                im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=150, threshold=2)).convert("RGB")
            pw, ph = im.size  # coordinates come back in the processed image's pixels
            data = pytesseract.image_to_data(im, lang=self.lang, config=f"--psm {self.psm}", output_type=pytesseract.Output.DICT, timeout=self.timeout_s)
        words: list[Word] = []
        for i, text in enumerate(data["text"]):
            text = text.strip()
            conf = float(data["conf"][i])
            if not text or conf < 0:
                continue
            x, y, bw, bh = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
            words.append(Word(text=text, bbox=(round(x / pw, 5), round(y / ph, 5), round((x + bw) / pw, 5), round((y + bh) / ph, 5)), conf=round(conf / 100, 3)))
        mean = sum(x.conf for x in words) / len(words) if words else 0.0
        return OCRResult(words=words, mean_conf=round(mean, 4), engine=self.name, version=self.version(), width=w, height=h, params={"psm": self.psm, "lang": self.lang, "preprocess": self.preprocess})
