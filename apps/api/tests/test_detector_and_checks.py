"""Unit tests for the stricter validators and the rules detector added with recovery (TRD 10, 11.2, 12)."""
from __future__ import annotations

import pytest

from app.healing.detector import DetectorConfig, diagnose
from app.healing.features import ImageSignals, OcrSignals, PdfSignals, Signals
from app.validators.aggregate import aggregate
from app.validators.base import ValidatorConfig, VerifierResult
from app.validators.schema import well_formed_number

CFG = ValidatorConfig()
DET = DetectorConfig()
SHARP = ImageSignals(blur_score=0.9, skew_deg=0.0, contrast=60.0, noise=1.0)
GOOD_OCR = OcrSignals(mean_conf=0.95, min_conf=0.9, low_conf_fraction=0.0, disagreement=0.0, text_height_px=24.0)


@pytest.mark.parametrize("raw", ["00", "000", "007", "Rs. 000"])
def test_zero_fragments_are_not_amounts(raw: str) -> None:
    assert not well_formed_number(raw)


@pytest.mark.parametrize("raw", ["0", "0.50", "300.00", "10,620.00", "₹ 1,620.00", "9"])
def test_real_amounts_are_well_formed(raw: str) -> None:
    assert well_formed_number(raw)


def _res(**kw: str) -> dict[str, VerifierResult]:
    return {n: VerifierResult(n, s) for n, s in kw.items()}  # type: ignore[arg-type]


def test_require_pass_demands_a_pass_not_just_no_failure() -> None:
    r = _res(schema="pass", grounding="pass", legibility="pass", crossengine="pass", arithmetic="skipped")
    assert aggregate(r, CFG).eligible
    assert not aggregate(r, CFG, require_pass=("arithmetic",)).eligible
    r["arithmetic"] = VerifierResult("arithmetic", "pass")
    assert aggregate(r, CFG, require_pass=("arithmetic",)).eligible


def test_grounding_is_always_required() -> None:
    assert not aggregate(_res(schema="pass", legibility="pass", crossengine="pass"), CFG).eligible


def test_detector_blames_image_quality_first_and_says_why() -> None:
    d = diagnose(Signals(image=ImageSignals(0.05, 0.0, 60.0, 1.0), ocr=GOOD_OCR, failed_validators=("legibility",)), DET)
    assert d.category == "F1" and "The image is blurry." in d.reasons


def test_detector_tool_error_is_f4_and_garbled_pdf_is_f2() -> None:
    assert diagnose(Signals(tool_error="timed out"), DET).category == "F4"
    pdf = PdfSignals(text_layer=True, chars_per_page=900.0, garbage_ratio=0.6)
    assert diagnose(Signals(pdf=pdf), DET).category == "F2"


def test_clean_page_with_ungrounded_value_is_f3_and_missing_is_f5() -> None:
    clean = dict(image=SHARP, ocr=GOOD_OCR)
    assert diagnose(Signals(failed_validators=("grounding",), **clean), DET).category == "F3"  # type: ignore[arg-type]
    assert diagnose(Signals(missing_required=True, **clean), DET).category == "F5"  # type: ignore[arg-type]


def test_unexplained_failure_is_none_so_it_goes_to_review() -> None:
    d = diagnose(Signals(image=SHARP, ocr=GOOD_OCR, failed_validators=("schema",)), DET)
    assert d.category == "NONE" and not d.explained
