"""Grounding (hard) and cross-engine agreement (soft): is the value really in the source text?"""
from __future__ import annotations

from collections.abc import Sequence

from app.processing.align_bbox import align
from app.processing.types import Word
from app.validators.base import FieldView, ValidationContext, VerifierResult


def required_ratio(value: str, base: float) -> float:
    """Values containing digits (amounts, dates, ids) must match exactly after normalisation: one wrong digit is a different value."""
    return 1.0 if any(ch.isdigit() for ch in value) else base


def words_in_region(words: Sequence[Word], bbox: tuple[float, float, float, float], margin: float) -> list[Word]:
    x0, y0, x1, y1 = bbox[0] - margin, bbox[1] - margin, bbox[2] + margin, bbox[3] + margin
    return [w for w in words if x0 <= (w.bbox[0] + w.bbox[2]) / 2 <= x1 and y0 <= (w.bbox[1] + w.bbox[3]) / 2 <= y1]


class GroundingVerifier:
    name, hard = "grounding", True

    def run(self, ctx: ValidationContext) -> dict[str, VerifierResult]:
        out: dict[str, VerifierResult] = {}
        for f in ctx.fields:
            if f.value_raw is None:
                continue
            out[f.field_id] = self._one(f, ctx)
        return out

    def _one(self, f: FieldView, ctx: ValidationContext) -> VerifierResult:
        value = f.value_raw or ""
        page = list(ctx.words.get(f.page_no or 1, ()))
        if not page:
            return VerifierResult(self.name, "fail", "No source text to check against.")
        if f.bbox is not None:
            a = align(value, words_in_region(page, f.bbox, ctx.config.grounding_margin), required_ratio(value, ctx.config.grounding_min_ratio))
            ok = a.bbox is not None
            return VerifierResult(self.name, "pass" if ok else "fail",
                                  "Found in the cited region." if ok else "The value is not in the cited region.", round(a.ratio, 3))
        a = align(value, page, required_ratio(value, ctx.config.grounding_min_ratio))
        ok = a.bbox is not None
        return VerifierResult(self.name, "pass" if ok else "fail",
                              "Found on the page, but its exact location is not recorded." if ok else "The value is not on the page.", round(a.ratio, 3))


class CrossEngineVerifier:
    name, hard = "crossengine", False

    def run(self, ctx: ValidationContext) -> dict[str, VerifierResult]:
        out: dict[str, VerifierResult] = {}
        for f in ctx.fields:
            if f.value_raw is None:
                continue
            alt = list(ctx.alt_words.get(f.page_no or 1, ()))
            if not alt:
                continue  # no independent reading exists: not applicable, and it cannot count as a pass
            region = words_in_region(alt, f.bbox, ctx.config.crossengine_margin) if f.bbox else alt
            a = align(f.value_raw or "", region, required_ratio(f.value_raw or "", ctx.config.crossengine_min_ratio))
            ok = a.bbox is not None
            out[f.field_id] = VerifierResult(self.name, "pass" if ok else "fail",
                                             "A second, independent reading agrees." if ok else "A second reading does not agree.", round(a.ratio, 3))
        return out


class LegibilityVerifier:
    """Hard. Two readings of the same smeared pixels can agree on the same wrong text, so the source words themselves
    must have been read with enough confidence. Text-layer words carry confidence 1.0."""
    name, hard = "legibility", True

    def run(self, ctx: ValidationContext) -> dict[str, VerifierResult]:
        out: dict[str, VerifierResult] = {}
        for f in ctx.fields:
            if f.value_raw is None:
                continue
            page = list(ctx.words.get(f.page_no or 1, ()))
            region = words_in_region(page, f.bbox, ctx.config.grounding_margin) if f.bbox else page
            a = align(f.value_raw, region, required_ratio(f.value_raw, ctx.config.grounding_min_ratio))
            if not a.words:
                continue  # grounding already fails; nothing to measure
            low = min(w.conf for w in a.words)
            ok = low >= ctx.config.legibility_min_conf
            out[f.field_id] = VerifierResult(self.name, "pass" if ok else "fail",
                                             "The text was read clearly." if ok else "The text was hard to read at this spot.", round(low, 3))
        return out
