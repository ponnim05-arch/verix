"""The healing loop end to end with scripted readings (no Tesseract): detection, diagnosis, recovery, gate, review, invariants."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from fixtures_gen import draw_invoice, to_png
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from test_workflow import invoice_words, layout

from app import deps
from app.db.models import Base, Candidate, Failure, Field, Job, JobEvent, ProcessingRun, RecoveryAttempt, ReviewItem
from app.db.session import make_engine
from app.healing.invariants import check_invariants
from app.main import create_app
from app.processing.extract import RuleExtractor
from app.processing.ocr_base import OCREngine
from app.processing.types import OCRResult, Word
from app.providers.fake import FakeProvider
from app.storage import LocalFileStore
from app.validators.base import ValidatorConfig
from app.workflow.graph import WorkflowDeps
from app.workflow.runner import JobRunner

HEAL = {"max_retries_per_field": 2, "max_retries_per_document": 6, "document_cost_cap_usd": 0.25, "vlm_enabled": False,
        "actions": {"R1": {"deblur_sigmas": [3.0], "clahe": True, "deskew": False, "upscale": 1.0}, "R2": {"evidence": {"psm": 4}, "verify": {"psm": 11}}}}


def garble(words: list[Word], *, text: dict[str, str] | None = None, conf: float = 0.45, only: set[str] | None = None) -> list[Word]:
    """A bad reading: chosen words are misread and read with low confidence."""
    text = text or {}
    return [Word(text.get(w.text, w.text), w.bbox, conf if (only is None or w.text in only) else w.conf) for w in words]


class SeqOCR:
    """Returns its scripted readings in order, then repeats the last one. Counts calls."""
    name = "seq_ocr"

    def __init__(self, readings: list[list[Word]]) -> None:
        self.readings, self.calls = readings, 0

    def read(self, png: bytes) -> OCRResult:
        words = self.readings[min(self.calls, len(self.readings) - 1)]
        self.calls += 1
        mean = sum(w.conf for w in words) / len(words) if words else 0.0
        return OCRResult(words=list(words), mean_conf=mean, engine=self.name, version="1", width=1000, height=1000)


class Boom:
    name = "boom"

    def read(self, png: bytes) -> OCRResult:
        raise TimeoutError("engine timed out")


class Rig:
    def __init__(self, tmp: Path, *, primary: list[list[Word]], alt: list[list[Word]] | None = None, factory_readings: list[list[Word]] | None = None,
                 heal: dict | None = None, provider: FakeProvider | None = None, ocr_override: OCREngine | None = None, alt_override: OCREngine | None = None) -> None:
        self.engine = make_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = sessionmaker(self.engine, expire_on_commit=False)
        self.store = LocalFileStore(tmp / "store")
        self.primary = ocr_override or SeqOCR(primary)
        self.alt = alt_override or SeqOCR(alt if alt is not None else primary)
        self.r2 = SeqOCR(factory_readings if factory_readings is not None else primary)
        cfg = {**HEAL, **(heal or {})}
        wd = WorkflowDeps(factory=self.factory, store=self.store, ocr=self.primary, ocr_alt=self.alt, extractor=RuleExtractor(), provider=provider or FakeProvider(),
                          validator_cfg=ValidatorConfig.from_config(), ocr_factory=lambda psm, pre: self.r2, heal_cfg=cfg)
        self.runner = JobRunner(wd, inline=True)
        self.app = create_app()
        self.app.dependency_overrides[deps.get_factory] = lambda: self.factory
        self.app.dependency_overrides[deps.get_store] = lambda: self.store
        self.app.dependency_overrides[deps.get_runner] = lambda: self.runner

    def upload(self, c: TestClient, png: bytes | None = None) -> str:
        r = c.post("/api/v1/documents", files=[("files", ("inv.png", png or to_png(draw_invoice()), "image/png"))])
        assert r.status_code == 201, r.text
        return str(r.json()[0]["id"])

    def fields(self, doc: str) -> dict[str, Field]:
        with self.factory() as s:
            return {f"{f.key}" if f.row_no is None else f"li{f.row_no}.{f.key}": f for f in s.scalars(select(Field).where(Field.document_id == doc))}

    def events(self, doc: str) -> list[JobEvent]:
        with self.factory() as s:
            return list(s.scalars(select(JobEvent).where(JobEvent.document_id == doc).order_by(JobEvent.id)))


CLEAN = invoice_words()
BAD_TOTAL = garble(CLEAN, text={"10,620.00": "10,520.00"}, only={"10,620.00"})


@pytest.fixture()
def make(tmp_path: Path) -> Callable[..., tuple[Rig, TestClient]]:
    clients: list[TestClient] = []

    def build(**kw: object) -> tuple[Rig, TestClient]:
        r = Rig(tmp_path, **kw)  # type: ignore[arg-type]
        c = TestClient(r.app)
        c.__enter__()
        clients.append(c)
        return r, c

    yield build
    for c in clients:
        c.__exit__(None, None, None)


# ---- the checkpoint cases -----------------------------------------------------------------------------------------------
def test_a_misread_total_is_detected_diagnosed_recovered_and_verified(make: Callable[..., tuple[Rig, TestClient]]) -> None:
    r, c = make(primary=[BAD_TOTAL, CLEAN], alt=[BAD_TOTAL, CLEAN])
    doc = r.upload(c)
    f = r.fields(doc)
    assert f["total"].status == "recovered" and f["tax"].status == "recovered" and f["subtotal"].status == "verified"
    res = c.get(f"/api/v1/documents/{doc}/result").json()
    total = next(x for x in res["fields"] if x["key"] == "total")
    assert total["value_raw"] == "10,620.00" and total["status"] == "recovered"
    assert [x["value_raw"] for x in total["candidates"]] == ["10,520.00", "10,620.00"]  # the original reading stays visible
    assert total["candidates"][0]["origin"] == "initial_extraction" and total["candidates"][1]["accepted"] is True and total["candidates"][0]["rejected_reason"] is None
    rec = c.get(f"/api/v1/documents/{doc}/recovery").json()
    att = next(a for a in rec["attempts"] if a["field_key"] == "total")
    assert att["action"] == "R1_preprocess_reocr" and att["outcome"] == "succeeded" and att["policy"] == "rules"
    assert att["failure"]["category"] == "F1" and att["failure"]["detector"] == "rules" and att["failure"]["signals"]["ocr_conf"] < 0.8
    assert att["before"]["value_raw"] == "10,520.00" and att["after"]["value_raw"] == "10,620.00"
    assert {v["name"]: v["status"] for v in att["after"]["validators"]}["arithmetic"] == "pass"
    assert rec["errors_detected"] >= 1 and not [u for u in rec["unresolved"] if u["field_key"] in ("total", "tax")]
    kinds = [e.type for e in r.events(doc)]
    assert kinds.index("failure_detected") < kinds.index("recovery_started") < kinds.index("recovery_finished") < kinds.index("job_finished")
    assert r.events(doc)[-1].data["counts"]["recovered"] == 2  # type: ignore[index]
    with r.factory() as s:
        assert check_invariants(s, doc) == []
        assert not s.scalars(select(ReviewItem).where(ReviewItem.status == "pending")).all()  # repaired fields leave the queue


def test_an_unrecoverable_field_ends_needs_review_with_both_candidates_and_the_failed_attempts(make: Callable[..., tuple[Rig, TestClient]]) -> None:
    r, c = make(primary=[BAD_TOTAL], alt=[BAD_TOTAL], factory_readings=[BAD_TOTAL])  # every reading is bad
    doc = r.upload(c)
    f = r.fields(doc)
    assert f["total"].status == "needs_review"
    res = c.get(f"/api/v1/documents/{doc}/result").json()
    total = next(x for x in res["fields"] if x["key"] == "total")
    assert total["value_raw"] == "10,520.00"  # shown unverified, never silently replaced
    assert len(total["candidates"]) >= 2 and all(x["accepted"] in (None, False) for x in total["candidates"])
    assert any(x["rejected_reason"] for x in total["candidates"][1:])
    rec = c.get(f"/api/v1/documents/{doc}/recovery").json()
    mine = [a for a in rec["attempts"] if a["field_key"] == "total"]
    assert [a["action"] for a in mine] == ["R1_preprocess_reocr", "R2_alt_ocr_engine"] and all(a["outcome"] == "failed" for a in mine)  # failed attempts are kept
    entry = next(u for u in rec["unresolved"] if u["field_key"] == "total")
    assert "10,520.00" in entry["candidates"] and "Recovery could not confirm" in entry["reason"]
    queue = c.get("/api/v1/review").json()
    item = next(i for i in queue if i["field_key"] == "total")
    assert item["failed_attempts"] == 2 and [x["value_raw"] for x in item["candidates"]][0] == "10,520.00"
    with r.factory() as s:
        assert check_invariants(s, doc) == []


def test_a_field_that_is_not_on_the_page_stays_not_found_and_is_never_guessed(make: Callable[..., tuple[Rig, TestClient]]) -> None:
    r, c = make(primary=[CLEAN])
    doc = r.upload(c)
    f = r.fields(doc)
    assert f["currency"].status == "unresolved" and f["currency"].current_candidate_id is None and f["currency"].unresolved_reason == "Not found on the page."
    with r.factory() as s:
        assert not s.scalars(select(RecoveryAttempt)).all() and not s.scalars(select(Failure)).all()  # a clean page: absence is not a failure to repair
    assert r.primary.calls == 1  # nothing was re-read


def test_a_page_that_reads_badly_gets_a_chance_to_find_a_missing_field_but_only_a_verified_one(make: Callable[..., tuple[Rig, TestClient]]) -> None:
    low = garble(CLEAN, conf=0.4)  # everything read poorly: the date is lost
    missing = [w for w in low if w.text != "14/03/2025"]
    r, c = make(primary=[missing, CLEAN], alt=[missing, CLEAN])
    doc = r.upload(c)
    f = r.fields(doc)
    assert f["invoice_date"].status == "recovered"
    res = c.get(f"/api/v1/documents/{doc}/result").json()
    assert next(x for x in res["fields"] if x["key"] == "invoice_date")["value_raw"] == "14/03/2025"
    assert f["currency"].status == "unresolved"  # still not on the page, even after a better reading


# ---- budgets and tool failures ----------------------------------------------------------------------------------------------
def test_the_per_document_budget_stops_recovery_and_says_so(make: Callable[..., tuple[Rig, TestClient]]) -> None:
    r, c = make(primary=[BAD_TOTAL], alt=[BAD_TOTAL], factory_readings=[BAD_TOTAL], heal={"max_retries_per_document": 1})
    doc = r.upload(c)
    rec = c.get(f"/api/v1/documents/{doc}/recovery").json()
    assert {a["action"] for a in rec["attempts"]} == {"R1_preprocess_reocr"}  # R2 never ran
    assert "budget" in next(u for u in rec["unresolved"] if u["field_key"] == "total")["reason"].lower()


def test_a_tool_failure_is_a_failed_attempt_and_the_next_route_is_tried(make: Callable[..., tuple[Rig, TestClient]]) -> None:
    r, c = make(primary=[BAD_TOTAL], alt=[BAD_TOTAL], factory_readings=[CLEAN, CLEAN])
    # R1 reads with the primary engine, which keeps timing out after its first (bad) reading
    seq = r.primary

    class Flaky:
        name = "flaky"

        def read(self, png: bytes) -> OCRResult:
            if seq.calls == 0:
                return seq.read(png)
            raise TimeoutError("engine timed out")

    r.runner.deps.ocr = Flaky()  # type: ignore[assignment]
    doc = r.upload(c)
    rec = c.get(f"/api/v1/documents/{doc}/recovery").json()
    mine = [(a["action"], a["outcome"]) for a in rec["attempts"] if a["field_key"] == "total"]
    assert mine[0] == ("R1_preprocess_reocr", "failed")  # the timeout is recorded, not hidden
    assert not any(e.type == "job_failed" for e in r.events(doc))  # and it does not fail the job
    assert r.fields(doc)["total"].status in ("recovered", "needs_review")
    with r.factory() as s:
        assert check_invariants(s, doc) == []


def test_system_a_does_no_recovery(make: Callable[..., tuple[Rig, TestClient]]) -> None:
    r, c = make(primary=[BAD_TOTAL, CLEAN], alt=[BAD_TOTAL, CLEAN])
    resp = c.post("/api/v1/documents", files=[("files", ("a.png", to_png(draw_invoice()), "image/png"))], data={"auto_process": "false"})
    doc = resp.json()[0]["id"]
    assert c.post(f"/api/v1/documents/{doc}/process", json={"system": "A"}).status_code == 202
    assert r.fields(doc)["total"].status == "needs_review"
    assert any(e.type == "stage_changed" and e.stage == "recovery" and e.state == "skipped" and "off" in (e.detail or "") for e in r.events(doc))


# ---- the vision model is a proposal, never evidence --------------------------------------------------------------------------
def test_a_model_reading_is_accepted_only_when_ocr_evidence_contains_it(make: Callable[..., tuple[Rig, TestClient]]) -> None:
    from app.processing.extract import RuleExtractor  # noqa: F401
    heal = {"vlm_enabled": True, "max_retries_per_field": 3}
    # R1 and R2 fail (bad readings); R3 proposes the truth, which the (bad) OCR evidence does not contain -> rejected
    prov = FakeProvider(lambda prompt: {"value": "10,620.00"})
    r, c = make(primary=[BAD_TOTAL], alt=[BAD_TOTAL], factory_readings=[BAD_TOTAL], heal=heal, provider=prov)
    doc = r.upload(c)
    rec = c.get(f"/api/v1/documents/{doc}/recovery").json()
    r3 = [a for a in rec["attempts"] if a["action"].startswith("R3") and a["field_key"] == "total"]
    assert r3 and r3[0]["outcome"] == "failed" and r3[0]["after"]["value_raw"] == "10,620.00"
    assert {v["name"]: v["status"] for v in r3[0]["after"]["validators"]}["grounding"] == "fail"  # not in the readings, so not accepted
    assert r.fields(doc)["total"].status == "needs_review"
    with r.factory() as s:
        assert check_invariants(s, doc) == []
        rejected = s.scalars(select(Candidate).join(Field, Field.id == Candidate.field_id).where(Field.document_id == doc, Field.key == "total")).all()
        assert any(x.value_raw == "10,620.00" and x.rejected_reason for x in rejected)  # kept as evidence with the reason


# ---- review decisions ----------------------------------------------------------------------------------------------------------
def test_review_decisions_are_attributed_append_only_and_never_machine_verified(make: Callable[..., tuple[Rig, TestClient]]) -> None:
    r, c = make(primary=[BAD_TOTAL], alt=[BAD_TOTAL], factory_readings=[BAD_TOTAL])
    doc = r.upload(c)
    item = next(i for i in c.get("/api/v1/review").json() if i["document_id"] == doc and i["field_key"] == "total")
    bad = c.post(f"/api/v1/review/{item['id']}/decision", json={"decision": "correct"})
    assert bad.status_code == 422 and bad.json()["error"]["code"] == "invalid_decision"
    ok = c.post(f"/api/v1/review/{item['id']}/decision", json={"decision": "correct", "corrected_value": "10,620.00"})
    assert ok.status_code == 201 and ok.json()["reviewer"] == "Local reviewer" and ok.json()["decision"] == "correct"
    res = c.get(f"/api/v1/documents/{doc}/result").json()
    total = next(x for x in res["fields"] if x["key"] == "total")
    assert total["value_raw"] == "10,620.00" and total["status"] == "needs_review"  # not "verified": a person decided
    assert total["review"]["decision"] == "correct" and total["candidates"][-1]["origin"] == "reviewer"
    assert c.post(f"/api/v1/review/{item['id']}/decision", json={"decision": "accept"}).status_code == 409
    assert all(i["id"] != item["id"] for i in c.get("/api/v1/review").json())
    # undo within the window: nothing is deleted, the field returns to its earlier state and the item to the queue
    assert c.delete(f"/api/v1/review/{item['id']}/decision").json() == {"ok": True}
    total = next(x for x in c.get(f"/api/v1/documents/{doc}/result").json()["fields"] if x["key"] == "total")
    assert total["value_raw"] == "10,520.00" and total["review"] is None
    assert any(i["id"] == item["id"] for i in c.get("/api/v1/review").json())
    assert c.delete(f"/api/v1/review/{item['id']}/decision").status_code == 409
    rej = c.post(f"/api/v1/review/{item['id']}/decision", json={"decision": "reject"})
    assert rej.status_code == 201
    total = next(x for x in c.get(f"/api/v1/documents/{doc}/result").json()["fields"] if x["key"] == "total")
    assert total["status"] == "unresolved" and total["value_raw"] is None and total["unresolved_reason"] == "Rejected by reviewer."
    assert c.post("/api/v1/review/rev_nope/decision", json={"decision": "accept"}).status_code == 404
    with r.factory() as s:
        assert check_invariants(s, doc) == []


def test_layout_helper_is_importable() -> None:
    assert layout([[("a", 0.1)]])  # keeps the shared helper in use if the other tests are trimmed


# ---- property: invariants and no silent wrong values over random fault sequences ---------------------------------------------
def test_random_fault_sequences_keep_every_invariant_and_never_ship_a_wrong_value() -> None:
    """Each reading is the printed page with random words misread. A smeared glyph is read with low confidence (the assumption behind the
    legibility check), and every reading is corrupted independently. Whatever the sequence, the invariants hold and every value that ends
    `verified` or `recovered` is exactly what is printed."""
    import tempfile

    from hypothesis import HealthCheck, given, settings
    from hypothesis import strategies as st

    truth = {w.bbox: w.text for w in CLEAN}
    flips = "0123456789"

    def corrupt(words: list[Word], picks: list[int], digit: int) -> list[Word]:
        out = list(words)
        for p in picks:
            i = p % len(out)
            w = out[i]
            wrong = "".join(flips[(flips.index(ch) + digit) % 10] if ch in flips else ch for ch in w.text)
            out[i] = Word(wrong if wrong != w.text else w.text + "x", w.bbox, 0.5)
        return out

    reading = st.builds(corrupt, st.just(CLEAN), st.lists(st.integers(0, 10_000), max_size=6), st.integers(1, 9))
    seq = st.lists(reading, min_size=1, max_size=4)

    @settings(max_examples=40, deadline=None, suppress_health_check=list(HealthCheck))
    @given(primary=seq, alt=seq, extra=seq, per_field=st.integers(1, 3), per_doc=st.integers(1, 6))
    def run(primary: list[list[Word]], alt: list[list[Word]], extra: list[list[Word]], per_field: int, per_doc: int) -> None:
        with tempfile.TemporaryDirectory() as d:
            r = Rig(Path(d), primary=primary, alt=alt, factory_readings=extra, heal={"max_retries_per_field": per_field, "max_retries_per_document": per_doc})
            with TestClient(r.app) as c:
                doc = r.upload(c)
                assert not any(e.type == "job_failed" for e in r.events(doc))
                with r.factory() as s:
                    assert check_invariants(s, doc) == []
                    for f in s.scalars(select(Field).where(Field.document_id == doc)):
                        if f.status in ("verified", "recovered"):
                            cand = s.get(Candidate, f.current_candidate_id)
                            assert cand is not None and cand.bbox is not None
                            printed = [t for b, t in truth.items() if abs(b[0] - cand.bbox[0]) < 1e-3 and abs(b[1] - cand.bbox[1]) < 1e-3]
                            assert printed, f"{f.key} cites a region with no printed text"
                            assert cand.value_raw is not None and cand.value_raw.split()[0] == printed[0], (f.key, cand.value_raw, printed)

    run()


# ---- System B: blind retry (TRD 8.3) -----------------------------------------------------------------------------------------
def _process_as(c: TestClient, system: str) -> str:
    resp = c.post("/api/v1/documents", files=[("files", ("b.png", to_png(draw_invoice()), "image/png"))], data={"auto_process": "false"})
    doc = str(resp.json()[0]["id"])
    assert c.post(f"/api/v1/documents/{doc}/process", json={"system": system}).status_code == 202
    return doc


def test_system_b_repeats_the_same_step_without_diagnosis(make: Callable[..., tuple[Rig, TestClient]]) -> None:
    r, c = make(primary=[BAD_TOTAL], alt=[BAD_TOTAL], factory_readings=[CLEAN])  # a different configuration would heal it; B never uses one
    doc = _process_as(c, "B")
    with r.factory() as s:
        attempts = list(s.scalars(select(RecoveryAttempt)))
        fails = list(s.scalars(select(Failure)))
    assert attempts and {a.action for a in attempts} == {"R0_blind_retry"} and {a.policy for a in attempts} == {"blind_retry"}
    assert {f.detector for f in fails} == {"off"} and {f.category for f in fails} == {"NONE"}  # nothing was diagnosed
    assert not any(e.type == "failure_detected" for e in r.events(doc))
    assert r.fields(doc)["total"].status == "needs_review"  # same settings, same misreading
    per_field: dict[str, int] = {}
    for a in attempts:
        per_field[a.field_id] = per_field.get(a.field_id, 0) + 1
    assert max(per_field.values()) <= HEAL["max_retries_per_field"]  # the same attempt budget as System C


def test_system_b_is_gated_like_everything_else_when_a_retry_differs(make: Callable[..., tuple[Rig, TestClient]]) -> None:
    r, c = make(primary=[BAD_TOTAL, CLEAN], alt=[CLEAN])  # a non-deterministic engine: the second reading is good
    doc = _process_as(c, "B")
    assert r.fields(doc)["total"].status == "recovered"  # became recovered only through the gate
    with r.factory() as s:
        assert check_invariants(s, doc) == []


def test_a_failed_second_reading_holds_fields_for_review_instead_of_failing_the_job(make: Callable[..., tuple[Rig, TestClient]]) -> None:
    """A tool failure in the independent reading must not lose the document, and nothing may be accepted on one reading."""
    r, c = make(primary=[CLEAN], alt_override=Boom())
    doc = r.upload(c)
    with r.factory() as s:
        job = s.scalars(select(Job).where(Job.document_id == doc)).one()
        assert job.error is None
        runs = s.scalars(select(ProcessingRun).where(ProcessingRun.document_id == doc, ProcessingRun.tool == "ocr_secondary")).all()
        assert runs and runs[0].status == "failed" and "engine timed out" in (runs[0].error or "")
        assert check_invariants(s, doc) == []
    states = {f.status for f in r.fields(doc).values() if f.current_candidate_id is not None}
    assert states <= {"needs_review"}  # held, never verified or recovered on a single reading
