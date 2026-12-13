"""Upload -> extract -> result through the real routes with an in-memory DB and temp storage."""
from __future__ import annotations

import io
import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from fixtures_gen import blur, draw_invoice, to_jpeg, to_png, to_scanned_pdf, to_text_pdf
from sqlalchemy.orm import Session, sessionmaker

from app import deps
from app.db.models import Base, Candidate, Field
from app.db.session import make_engine
from app.main import create_app
from app.processing.extract import RuleExtractor
from app.processing.ocr_tesseract import TesseractEngine
from app.storage import LocalFileStore
from app.validators.base import ValidatorConfig
from app.workflow.graph import WorkflowDeps
from app.workflow.runner import JobRunner

pytestmark = pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract not installed")


@pytest.fixture()
def env(tmp_path: Path) -> Iterator[tuple[TestClient, sessionmaker[Session]]]:
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    store = LocalFileStore(tmp_path / "store")
    app = create_app()

    runner = JobRunner(WorkflowDeps(factory=factory, store=store, ocr=TesseractEngine(6), ocr_alt=TesseractEngine(6, name="tesseract_alt", preprocess="enhance"),
                                    extractor=RuleExtractor(), provider=None, validator_cfg=ValidatorConfig.from_config()), inline=True)
    app.dependency_overrides[deps.get_factory] = lambda: factory
    app.dependency_overrides[deps.get_store] = lambda: store
    app.dependency_overrides[deps.get_runner] = lambda: runner
    with TestClient(app) as c:
        yield c, factory


def _upload(c: TestClient, name: str, data: bytes, mime: str = "image/png", **form: str):  # type: ignore[no-untyped-def]
    return c.post("/api/v1/documents", files=[("files", (name, io.BytesIO(data), mime))], data=form)


def test_png_invoice_end_to_end(env: tuple[TestClient, sessionmaker[Session]]) -> None:
    c, _ = env
    r = _upload(c, "inv.png", to_png(draw_invoice()))
    assert r.status_code == 201
    doc = r.json()[0]
    assert doc["category"] == "invoice" and doc["page_count"] == 1 and doc["is_sample"] is False
    res = c.get(f"/api/v1/documents/{doc['id']}/result").json()
    by = {f["key"]: f for f in res["fields"]}
    assert by["vendor"]["value_raw"] == "Mehta Traders" and by["total"]["value_raw"] == "10,620.00"
    assert by["total"]["value_norm"] == {"amount": "10620.00", "currency": None}  # no currency printed -> not invented
    assert by["total"]["status"] == "verified"  # the gate passed: grounded, consistent, and a second reading agrees
    got = {v["name"]: v["status"] for v in by["total"]["validators"]}
    assert all(got[k] == "pass" for k in ("schema", "arithmetic", "grounding", "legibility", "crossengine"))
    assert res["document"]["status"] == "partially_verified" and res["document"]["counts"]["unresolved"] == 2  # currency, discount: not on the page
    assert by["total"]["source"]["bbox"] and by["total"]["source"]["method"].startswith("tesseract+")
    assert by["currency"]["value_raw"] is None and by["currency"]["status"] == "unresolved" and by["currency"]["unresolved_reason"]
    assert len(res["line_items"]) == 2
    assert c.get(res["pages"][0]["image_url"]).headers["content-type"] == "image/png"


def test_blank_gstin_stays_unresolved(env: tuple[TestClient, sessionmaker[Session]]) -> None:
    c, _ = env
    doc = _upload(c, "x.png", to_png(draw_invoice(cust_gstin=None))).json()[0]
    by = {f["key"]: f for f in c.get(f"/api/v1/documents/{doc['id']}/result").json()["fields"]}
    assert by["customer_gstin"]["value_raw"] is None and by["customer_gstin"]["status"] == "unresolved"


def test_text_layer_pdf_uses_pdf_words(env: tuple[TestClient, sessionmaker[Session]]) -> None:
    c, _ = env
    lines = ["Acme Supplies", "TAX INVOICE", "Invoice No: AC-7788", "Date: 02/04/2025", "Subtotal 1,000.00", "GST 18% 180.00", "Total 1,180.00"] + ["padding line to exceed the text layer minimum"] * 3
    doc = _upload(c, "t.pdf", to_text_pdf(lines), "application/pdf").json()[0]
    by = {f["key"]: f for f in c.get(f"/api/v1/documents/{doc['id']}/result").json()["fields"]}
    assert by["invoice_number"]["value_raw"] == "AC-7788" and by["total"]["value_raw"] == "1,180.00"
    assert by["total"]["source"]["method"].startswith("pdf_text_layer+")


def test_scanned_pdf_goes_through_ocr(env: tuple[TestClient, sessionmaker[Session]]) -> None:
    c, _ = env
    doc = _upload(c, "s.pdf", to_scanned_pdf(draw_invoice()), "application/pdf").json()[0]
    by = {f["key"]: f for f in c.get(f"/api/v1/documents/{doc['id']}/result").json()["fields"]}
    assert by["total"]["value_raw"] == "10,620.00" and by["total"]["source"]["method"].startswith("tesseract+")


def test_blurry_jpeg_is_never_guessed(env: tuple[TestClient, sessionmaker[Session]]) -> None:
    """Whatever a blurred page yields, an unreadable value must be absent, not made up."""
    c, factory = env
    doc = _upload(c, "b.jpg", to_jpeg(blur(draw_invoice(), 7.0)), "image/jpeg").json()[0]
    with factory() as s:
        for f in s.query(Field).filter(Field.document_id == doc["id"]):
            if f.status == "unresolved":
                assert f.current_candidate_id is None
            else:
                cand = s.get(Candidate, f.current_candidate_id)
                assert cand is not None and cand.value_raw and cand.origin == "extract"


@pytest.mark.parametrize(("name", "data", "status", "code"), [
    ("note.txt", b"hello world", 415, "unsupported_type"),
    ("fake.pdf", b"not really a pdf at all", 415, "unsupported_type"),
    ("broken.pdf", b"%PDF-1.4\n garbage", 422, "corrupt_file"),
    ("broken.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 20, 422, "corrupt_file"),
])
def test_rejections_use_contract_error_shape(env: tuple[TestClient, sessionmaker[Session]], name: str, data: bytes, status: int, code: str) -> None:
    c, factory = env
    r = _upload(c, name, data)
    assert r.status_code == status and r.json()["error"]["code"] == code and r.json()["error"]["message"]
    with factory() as s:
        assert s.query(Field).count() == 0
    assert c.get("/api/v1/documents").json() == []


def test_oversized_file_rejected(env: tuple[TestClient, sessionmaker[Session]], monkeypatch: pytest.MonkeyPatch) -> None:
    import app.api.routes_documents as rd

    monkeypatch.setattr(rd, "get_limits", lambda: (1000, 20))
    r = _upload(env[0], "big.png", to_png(draw_invoice()))
    assert r.status_code == 413 and r.json()["error"]["code"] == "file_too_large"


def test_one_bad_file_stores_nothing(env: tuple[TestClient, sessionmaker[Session]]) -> None:
    c, _ = env
    files = [("files", ("ok.png", io.BytesIO(to_png(draw_invoice())), "image/png")), ("files", ("bad.txt", io.BytesIO(b"x"), "text/plain"))]
    assert c.post("/api/v1/documents", files=files).status_code == 415
    assert c.get("/api/v1/documents").json() == []


def test_list_filter_patch_and_404(env: tuple[TestClient, sessionmaker[Session]]) -> None:
    c, _ = env
    doc = _upload(c, "inv.png", to_png(draw_invoice())).json()[0]
    assert [d["id"] for d in c.get("/api/v1/documents", params={"q": "inv"}).json()] == [doc["id"]]
    assert c.get("/api/v1/documents", params={"status": "verified"}).json() == []
    patched = c.patch(f"/api/v1/documents/{doc['id']}", json={"category": "receipt"}).json()
    assert patched["category"] == "receipt" and patched["category_source"] == "user"
    r = c.get("/api/v1/documents/doc_missing/result")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"


def test_user_category_is_respected_and_reprocess_is_idempotent(env: tuple[TestClient, sessionmaker[Session]]) -> None:
    c, factory = env
    doc = _upload(c, "inv.png", to_png(draw_invoice()), category="receipt").json()[0]
    assert doc["category"] == "receipt" and doc["category_source"] == "user"
    with factory() as s:
        n = s.query(Candidate).count()
    r = c.post(f"/api/v1/documents/{doc['id']}/process")
    assert r.status_code == 202 and r.json()["state"] == "completed"  # the inline test runner finishes before returning
    with factory() as s:
        assert s.query(Candidate).count() == n  # evidence is append-only; nothing re-written


def test_overview_counts_only_real_documents(env: tuple[TestClient, sessionmaker[Session]]) -> None:
    c, _ = env
    assert c.get("/api/v1/overview").json()["totals"]["processed"] == 0
    _upload(c, "inv.png", to_png(draw_invoice()))
    ov = c.get("/api/v1/overview").json()
    assert ov["totals"]["processed"] == 1 and ov["totals"]["needs_review"] == 1 and ov["is_sample"] is False


def test_events_are_derived_from_persisted_runs(env: tuple[TestClient, sessionmaker[Session]]) -> None:
    c, _ = env
    doc = _upload(c, "inv.png", to_png(draw_invoice())).json()[0]
    evs = c.get(f"/api/v1/documents/{doc['id']}/events", headers={"Accept": "application/json"}).json()
    assert evs[0]["type"] == "job_started" and evs[-1]["type"] == "job_finished"
    done = {e["stage"] for e in evs if e["type"] == "stage_changed" and e["state"] == "done"}
    assert {"uploaded", "classification", "ocr", "extraction"} <= done
    assert any(e["type"] == "field_extracted" and e["data"]["bbox"] for e in evs)
    assert {"error_detection", "source_verification"} <= done
    assert evs[-1]["data"]["counts"]["verified"] == 16 and "16 of 18 fields verified" in evs[-1]["detail"]
    sse = c.get(f"/api/v1/documents/{doc['id']}/events", headers={"Accept": "text/event-stream"})
    assert sse.headers["content-type"].startswith("text/event-stream") and sse.text.count("data: ") == len(evs)
    assert c.get("/api/v1/documents/nope/events").status_code == 404


TRUTH = {"Mehta Traders", "INV-2041", "14/03/2025", "9,000.00", "1,620.00", "10,620.00", "Sharma Enterprises", "27AAPFU0939F1ZV",
         "Steel bolts", "Copper wire", "10", "20", "300.00", "3,000.00", "6,000.00"}


@pytest.mark.parametrize("radius", [2.0, 3.5, 5.0, 7.0])
def test_never_invent_under_blur_verified_values_are_all_true(env: tuple[TestClient, sessionmaker[Session]], radius: float) -> None:
    """Whatever damage the page has, every field the gate calls verified must carry a value that is really on the invoice."""
    c, _ = env
    doc = _upload(c, "b.jpg", to_jpeg(blur(draw_invoice(), radius)), "image/jpeg").json()[0]
    res = c.get(f"/api/v1/documents/{doc['id']}/result").json()
    cells = res["fields"] + [x for li in res["line_items"] for x in li["cells"].values()]
    for f in cells:
        if f["status"] in ("verified", "recovered"):
            assert f["value_raw"] in TRUTH, (f["key"], f["value_raw"])
        if f["status"] == "unresolved":
            assert f["value_raw"] is None


def test_seeded_total_error_is_held_for_review_with_evidence(env: tuple[TestClient, sessionmaker[Session]]) -> None:
    c, _ = env
    doc = _upload(c, "bad.png", to_png(draw_invoice(total="10,720.00"))).json()[0]
    by = {f["key"]: f for f in c.get(f"/api/v1/documents/{doc['id']}/result").json()["fields"]}
    assert by["total"]["status"] == "needs_review" and by["total"]["value_raw"] == "10,720.00"  # shown, never silently corrected
    assert {v["name"]: v["status"] for v in by["total"]["validators"]}["arithmetic"] == "fail"
    assert by["total"]["candidates"][0]["value_raw"] == "10,720.00" and by["total"]["candidates"][0]["origin"] == "initial_extraction"
    assert by["subtotal"]["status"] == "verified"  # supported by the line-item sum
    queue = c.get("/api/v1/review").json()
    assert any(r["field_key"] == "total" and "does not add up" in r["reason"].lower() and r["document_id"] == doc["id"] for r in queue)


def test_seeded_dropped_line_item_is_held_for_review(env: tuple[TestClient, sessionmaker[Session]]) -> None:
    c, _ = env
    doc = _upload(c, "drop.png", to_png(draw_invoice(items=[("Steel bolts", "10", "300.00", "3,000.00")]))).json()[0]
    res = c.get(f"/api/v1/documents/{doc['id']}/result").json()
    assert res["line_items"][0]["cells"]["amount"]["status"] == "needs_review"
    assert {f["key"]: f for f in res["fields"]}["subtotal"]["status"] == "needs_review"
    assert {f["key"]: f for f in res["fields"]}["total"]["status"] == "verified"


def test_invariants_hold_after_processing(env: tuple[TestClient, sessionmaker[Session]]) -> None:
    from app.healing.invariants import check_invariants

    c, factory = env
    for im in (draw_invoice(), blur(draw_invoice(), 4.0), draw_invoice(total="10,720.00")):
        _upload(c, "x.png", to_png(im))
    with factory() as s:
        assert check_invariants(s) == []
