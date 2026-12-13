"""Contract tests: TRD Section 5 examples and every fixture validate against the models (NFR-6)."""
import json
from pathlib import Path

import pytest

from app.schemas import contract as C

FIX = Path(__file__).resolve().parents[3] / "packages" / "contract" / "fixtures"


def test_trd_5_2_example_field_validates() -> None:
    f = C.ExtractedField.model_validate({
        "key": "total", "label": "Total amount", "group": "totals", "value_raw": "25,000.00",
        "value_norm": {"amount": "25000.00", "currency": "INR"}, "status": "recovered", "heuristic_confidence": 0.93,
        "source": {"page_no": 1, "bbox": [0.62, 0.81, 0.91, 0.86], "method": "paddleocr+preprocess_v1", "tool_version": "x.y.z"},
        "validators": [{"name": "arithmetic", "status": "pass", "detail": "ok"}],
        "candidates": [{"value_raw": "2,500.00", "origin": "initial_extraction", "superseded_by_attempt": "att_02", "rejected_reason": "arithmetic fail"},
                       {"value_raw": "25,000.00", "origin": "att_02", "accepted": True}],
        "attempt_ids": ["att_01", "att_02"], "review": None})
    assert f.status == "recovered"


def test_unresolved_example_validates() -> None:
    f = C.ExtractedField.model_validate({"key": "customer_gstin", "label": "Customer GSTIN", "group": "parties", "value_raw": None,
        "value_norm": None, "status": "unresolved", "heuristic_confidence": None, "source": None, "validators": [],
        "candidates": [], "attempt_ids": [], "unresolved_reason": "No supportable value found in the document", "review": None})
    assert f.value_raw is None


def test_unknown_status_rejected() -> None:
    with pytest.raises(ValueError):
        C.ExtractedField.model_validate({"key": "k", "label": "l", "group": "g", "value_raw": "1", "status": "great"})


def test_bbox_must_have_four_numbers() -> None:
    with pytest.raises(ValueError):
        C.Source.model_validate({"page_no": 1, "bbox": [0.1, 0.2], "method": "m", "tool_version": "v"})


@pytest.mark.parametrize("path", sorted(FIX.glob("result.*.json")))
def test_result_fixtures(path: Path) -> None:
    r = C.DocumentResult.model_validate_json(path.read_text())
    assert r.document.is_sample is True
    for f in [*r.fields, *(c for li in r.line_items for c in li.cells.values())]:
        assert (f.status != "unresolved") or f.value_raw is None  # FR-NI-2
        if f.source and f.source.bbox:
            assert all(0 <= v <= 1 for v in f.source.bbox)


@pytest.mark.parametrize("path", sorted(FIX.glob("recovery.*.json")))
def test_recovery_fixtures(path: Path) -> None:
    C.RecoveryHistory.model_validate_json(path.read_text())


@pytest.mark.parametrize("path", sorted(FIX.glob("events.*.json")))
def test_event_fixtures(path: Path) -> None:
    events = [C.ProcessingEvent.model_validate(e) for e in json.loads(path.read_text())]
    assert events[0].type == "job_started" and events[-1].type == "job_finished"


def test_aggregate_fixtures() -> None:
    C.OverviewMetrics.model_validate_json((FIX / "overview.json").read_text())
    for d in json.loads((FIX / "documents.json").read_text()):
        C.DocumentSummary.model_validate(d)
    for r in json.loads((FIX / "review.json").read_text()):
        C.ReviewItem.model_validate(r)


def test_openapi_exports_contract_models() -> None:
    from app.main import create_app
    schemas = create_app().openapi()["components"]["schemas"]
    for name in ["DocumentResult", "RecoveryHistory", "ProcessingEvent", "OverviewMetrics", "ExtractedField"]:
        assert name in schemas
