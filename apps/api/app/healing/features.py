"""Signal features for diagnosis (TRD 11.1). Pure functions; nothing here reads or writes a field value."""
from __future__ import annotations

import io
from collections.abc import Sequence
from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image
from rapidfuzz import fuzz

from app.processing.align_bbox import align
from app.processing.preprocess import estimate_skew
from app.processing.types import Word
from app.validators.grounding import words_in_region


@dataclass(frozen=True)
class ImageSignals:
    blur_score: float       # Laplacian variance of a 1000 px wide copy, divided by pixel variance: low means blurry
    skew_deg: float
    contrast: float         # standard deviation of grey levels (0-255)
    noise: float            # Immerkaer noise estimate (grey levels)


@dataclass(frozen=True)
class OcrSignals:
    mean_conf: float | None
    min_conf: float | None
    low_conf_fraction: float | None
    disagreement: float | None   # 0 = the second reading agrees with the value, 1 = it does not
    text_height_px: float | None  # median word height: a resolution estimate


@dataclass(frozen=True)
class PdfSignals:
    text_layer: bool
    chars_per_page: float
    garbage_ratio: float


@dataclass(frozen=True)
class Signals:
    image: ImageSignals | None = None
    ocr: OcrSignals | None = None
    pdf: PdfSignals | None = None
    failed_validators: tuple[str, ...] = ()
    grounding_score: float | None = None
    tool_error: str | None = None
    missing_required: bool = False
    attempt_index: int = 0

    def flat(self) -> dict[str, float | bool | str | None]:
        """Flattened for the Recovery screen and the `failures.signals` column."""
        out: dict[str, float | bool | str | None] = {"attempt_index": self.attempt_index, "missing_required": self.missing_required}
        if self.image:
            out.update(blur_score=round(self.image.blur_score, 4), skew_deg=round(self.image.skew_deg, 2), contrast=round(self.image.contrast, 1),
                       noise=round(self.image.noise, 2))
        if self.ocr:
            out.update(ocr_conf=_r(self.ocr.mean_conf), ocr_min_conf=_r(self.ocr.min_conf), low_conf_fraction=_r(self.ocr.low_conf_fraction),
                       crossengine_agreement=None if self.ocr.disagreement is None else round(1 - self.ocr.disagreement, 3),
                       text_height_px=_r(self.ocr.text_height_px, 1))
        if self.pdf:
            out.update(text_layer=self.pdf.text_layer, chars_per_page=round(self.pdf.chars_per_page, 1), garbage_ratio=round(self.pdf.garbage_ratio, 3))
        if self.failed_validators:
            out["failed_validators"] = ",".join(self.failed_validators)
        if self.grounding_score is not None:
            out["grounding_score"] = round(self.grounding_score, 3)
        if self.tool_error:
            out["tool_error"] = self.tool_error
        return out


def _r(x: float | None, n: int = 3) -> float | None:
    return None if x is None else round(x, n)


def image_signals(png: bytes) -> ImageSignals:
    with Image.open(io.BytesIO(png)) as im:
        g = np.asarray(im.convert("L"))
    h, w = g.shape
    small = cv2.resize(g, (1000, max(1, int(h * 1000 / w))), interpolation=cv2.INTER_AREA).astype(np.float64)
    blur = float(cv2.Laplacian(small, cv2.CV_64F).var() / (small.var() + 1e-6))
    kernel = np.array([[1, -2, 1], [-2, 4, -2], [1, -2, 1]], dtype=np.float64)
    resp = cv2.filter2D(g.astype(np.float64), -1, kernel)[1:-1, 1:-1]
    noise = float(np.sqrt(np.pi / 2) / (6 * resp.size) * np.abs(resp).sum()) if resp.size else 0.0
    return ImageSignals(blur_score=blur, skew_deg=estimate_skew(png), contrast=float(g.std()), noise=noise)


def ocr_signals(words: Sequence[Word], alt_words: Sequence[Word], *, value: str | None, bbox: tuple[float, float, float, float] | None,
                margin: float, low_conf: float, image_height: int | None) -> OcrSignals:
    """Confidence of the words at the field's location (or the whole page when it has none), and agreement of a second reading."""
    region = words_in_region(words, bbox, margin) if bbox else list(words)
    confs = [w.conf for w in region]
    height = None
    if image_height and words:
        hs = sorted((w.bbox[3] - w.bbox[1]) * image_height for w in words)
        height = hs[len(hs) // 2]
    disagreement = None
    if value and alt_words:
        alt_region = words_in_region(alt_words, bbox, margin * 3) if bbox else list(alt_words)
        a = align(value, alt_region, 1.0 if any(ch.isdigit() for ch in value) else 0.88)
        disagreement = 0.0 if a.bbox is not None else 1.0 - min(a.ratio, 1.0)
    elif value and bbox and region:
        disagreement = 1.0 - fuzz.partial_ratio(value.lower(), " ".join(w.text for w in region).lower()) / 100
    return OcrSignals(mean_conf=sum(confs) / len(confs) if confs else None, min_conf=min(confs) if confs else None,
                      low_conf_fraction=sum(c < low_conf for c in confs) / len(confs) if confs else None, disagreement=disagreement,
                      text_height_px=height)
