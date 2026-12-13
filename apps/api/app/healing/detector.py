"""Rules-only failure detector, System C (TRD 11.2). Ordered rules; thresholds come from configs/default.yaml `detector`.

The detector explains a failure. It never decides a value and never changes a status: it returns a category that the
recovery policy maps to actions, and `NONE` when no rule explains the failure (the field then goes to review).
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from app.config import load_yaml_config
from app.healing.features import Signals

Category = Literal["F1", "F2", "F3", "F4", "F5", "NONE"]


@dataclass(frozen=True)
class DetectorConfig:
    blur_threshold: float = 0.25
    contrast_min: float = 15.0
    noise_max: float = 8.0
    skew_deg_max: float = 1.0
    text_height_min_px: float = 12.0
    ocr_conf_min: float = 0.80
    low_conf_fraction_max: float = 0.25
    disagreement_max: float = 0.30
    garbage_char_ratio_max: float = 0.15

    @classmethod
    def from_config(cls, cfg: Mapping[str, Any] | None = None) -> DetectorConfig:
        d = dict((cfg if cfg is not None else load_yaml_config()).get("detector", {}))
        base = cls()
        return cls(**{k: float(d.get(k, getattr(base, k))) for k in base.__dataclass_fields__})


@dataclass(frozen=True)
class Diagnosis:
    category: Category
    detector: str
    reasons: tuple[str, ...]  # which rules fired, in plain words

    @property
    def explained(self) -> bool:
        return self.category != "NONE"


def degraded_image(s: Signals, c: DetectorConfig) -> list[str]:
    """Image-quality findings. Each is a plain-language reason the page may have been read wrongly."""
    out: list[str] = []
    if s.image:
        if s.image.blur_score < c.blur_threshold:
            out.append("The image is blurry.")
        if s.image.contrast < c.contrast_min:
            out.append("The image has low contrast.")
        if s.image.noise > c.noise_max:
            out.append("The image is noisy.")
        if abs(s.image.skew_deg) > c.skew_deg_max:
            out.append("The page is tilted.")
    if s.ocr:
        if s.ocr.text_height_px is not None and s.ocr.text_height_px < c.text_height_min_px:
            out.append("The text is very small.")
        if s.ocr.mean_conf is not None and s.ocr.mean_conf < c.ocr_conf_min:
            out.append("The text was read with low confidence.")
        if s.ocr.low_conf_fraction is not None and s.ocr.low_conf_fraction > c.low_conf_fraction_max:
            out.append("Many words at this spot were hard to read.")
        if s.ocr.disagreement is not None and s.ocr.disagreement > c.disagreement_max:
            out.append("A second reading disagrees.")
    return out


def diagnose(s: Signals, c: DetectorConfig | None = None) -> Diagnosis:
    c = c or DetectorConfig.from_config()
    if s.tool_error:
        return Diagnosis("F4", "rules", (f"A tool failed: {s.tool_error}.",))
    if s.pdf and s.pdf.text_layer and s.pdf.garbage_ratio > c.garbage_char_ratio_max:
        return Diagnosis("F2", "rules", ("The PDF text layer is garbled.",))
    img = degraded_image(s, c)
    if img:
        return Diagnosis("F1", "rules", tuple(img))
    if "grounding" in s.failed_validators:
        return Diagnosis("F3", "rules", ("The value is not in the source text although the text was read clearly.",))
    if s.missing_required:
        return Diagnosis("F5", "rules", ("The field is not on the page.",))
    return Diagnosis("NONE", "rules", ("No check explains this failure.",))
