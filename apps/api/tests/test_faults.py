"""Seeded fault library and the demo endpoint (FR-EVAL-2, TRD 15.2)."""
from __future__ import annotations

import io
from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from fixtures_gen import draw_invoice, to_png, to_text_pdf
from PIL import Image
from test_workflow import Rig

from app.faults import FAULTS, SEVERITIES, ToolChaos, ToolTimeoutError, apply_fault, apply_image_fault, rasterise_pdf
from app.processing.ocr_base import FakeOCR
from app.processing.pdf import analyze_text_layer

PNG = to_png(draw_invoice())


def _gray(png: bytes) -> np.ndarray:
    return np.asarray(Image.open(io.BytesIO(png)).convert("L"))


def _sharpness(png: bytes) -> float:
    return float(cv2.Laplacian(_gray(png), cv2.CV_64F).var())


@pytest.mark.parametrize("fault", sorted(FAULTS))
def test_every_fault_is_deterministic_logged_and_changes_the_image(fault: str) -> None:
    a, rec = apply_image_fault(PNG, fault, seed=11)
    b, rec2 = apply_image_fault(PNG, fault, seed=11)
    assert a == b and rec == rec2
    assert rec.fault == fault and rec.seed == 11 and rec.category == "F1" and rec.params
    assert a != PNG and _gray(a).shape == _gray(PNG).shape or fault in ("rotation",)


def test_a_different_seed_gives_a_different_stochastic_result() -> None:
    a, _ = apply_image_fault(PNG, "noise", seed=1)
    b, _ = apply_image_fault(PNG, "noise", seed=2)
    assert a != b


@pytest.mark.parametrize("fault", ["blur", "downscale", "low_contrast"])
def test_severity_grid_is_monotonic(fault: str) -> None:
    if fault == "low_contrast":
        spread = [float(_gray(apply_image_fault(PNG, fault, seed=1, severity=s)[0]).std()) for s in SEVERITIES]
    else:
        spread = [_sharpness(apply_image_fault(PNG, fault, seed=1, severity=s)[0]) for s in SEVERITIES]
    assert spread[0] > spread[1] > spread[2]


def test_explicit_params_override_the_grid_and_are_recorded() -> None:
    _, rec = apply_image_fault(PNG, "blur", seed=1, severity="low", params={"sigma": 6.0})
    assert rec.params == {"sigma": 6.0}


def test_occlusion_blanks_only_the_requested_region() -> None:
    out, rec = apply_image_fault(PNG, "occlusion", seed=1, params={"region": [0.1, 0.1, 0.3, 0.2]})
    g = _gray(out)
    h, w = g.shape
    assert g[int(0.12 * h):int(0.18 * h), int(0.12 * w):int(0.28 * w)].max() == 0
    assert rec.params["region"] == [0.1, 0.1, 0.3, 0.2]


def test_unknown_fault_or_severity_is_rejected() -> None:
    with pytest.raises(KeyError):
        apply_image_fault(PNG, "gamma_rays", seed=1)
    with pytest.raises(KeyError):
        apply_image_fault(PNG, "blur", seed=1, severity="extreme")


def test_rasterising_a_pdf_removes_its_text_layer() -> None:
    pdf = to_text_pdf(["Mehta Traders Tax Invoice", "Invoice No: INV-2041 Date: 14/03/2025", "Subtotal 9,000.00 GST 1,620.00", "Total 10,620.00"])
    assert analyze_text_layer(pdf).has_text
    out, rec = rasterise_pdf(pdf, seed=4)
    assert not analyze_text_layer(out).has_text and rec.category == "F2" and rec.seed == 4
    with pytest.raises(ValueError):
        apply_fault(PNG, "image/png", "rasterise_pdf", seed=1)
    with pytest.raises(ValueError):
        apply_fault(pdf, "application/pdf", "blur", seed=1)


def test_tool_chaos_is_seeded_and_logs_every_injected_failure() -> None:
    def run(seed: int) -> list[str | None]:
        chaos = ToolChaos(FakeOCR([]), p_timeout=0.3, p_malformed=0.2, seed=seed)
        for _ in range(20):
            try:
                chaos.read(b"x")
            except (ToolTimeoutError, ValueError):
                pass
        return [e["injected"] for e in chaos.log]

    assert run(5) == run(5) and set(run(5)) >= {None, "timeout", "malformed"}
    always = ToolChaos(FakeOCR([]), p_timeout=1.0, seed=1)
    with pytest.raises(ToolTimeoutError):
        always.read(b"x")
    assert always.record.fault == "tool_chaos" and always.record.category == "F4"


# ---- demo endpoint ---------------------------------------------------------------------------------
@pytest.fixture()
def demo(tmp_path: Path) -> tuple[Rig, TestClient]:
    r = Rig(tmp_path)
    c = TestClient(r.app)
    c.__enter__()
    return r, c


def test_inject_fault_makes_a_labelled_sample_document_with_ground_truth(demo: tuple[Rig, TestClient]) -> None:
    _, c = demo
    r = c.post("/api/v1/demo/inject-fault", json={"fault": "blur", "severity": "medium", "seed": 9})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["is_sample"] is True and body["injected_fault"] == {"fault": "blur", "params": {"sigma": 3.5}, "seed": 9, "category": "F1"}
    assert body["filename"] == "sample_invoice_blur.png"


def test_inject_fault_can_derive_from_an_uploaded_document_and_keeps_its_sample_flag(demo: tuple[Rig, TestClient]) -> None:
    rig, c = demo
    src = rig.upload(c)
    r = c.post("/api/v1/demo/inject-fault", json={"fault": "noise", "document_id": src})
    assert r.status_code == 201 and r.json()["is_sample"] is False and r.json()["filename"] == "inv_noise.png"
    assert c.post("/api/v1/demo/inject-fault", json={"fault": "blur", "document_id": "doc_nope"}).status_code == 404


def test_inject_fault_rejects_unknown_or_inapplicable_faults(demo: tuple[Rig, TestClient]) -> None:
    _, c = demo
    assert c.post("/api/v1/demo/inject-fault", json={"fault": "gamma_rays"}).json()["error"]["code"] == "unknown_fault"
    assert c.post("/api/v1/demo/inject-fault", json={"fault": "rasterise_pdf"}).json()["error"]["code"] == "fault_not_applicable"


def test_inject_fault_is_off_when_the_flag_is_off_and_rate_limited(demo: tuple[Rig, TestClient], monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api import routes_demo as rd
    _, c = demo
    base = rd.load_yaml_config()
    monkeypatch.setattr(rd, "load_yaml_config", lambda: {**base, "demo": {"enable_fault_injection": False}})
    assert c.post("/api/v1/demo/inject-fault", json={"fault": "blur"}).json()["error"]["code"] == "demo_disabled"
    monkeypatch.setattr(rd, "load_yaml_config", lambda: {**base, "demo": {"enable_fault_injection": True, "rate_limit_per_hour": 1}})
    rd._recent.clear()
    assert c.post("/api/v1/demo/inject-fault", json={"fault": "blur"}).status_code == 201
    assert c.post("/api/v1/demo/inject-fault", json={"fault": "blur"}).status_code == 429
    rd._recent.clear()
