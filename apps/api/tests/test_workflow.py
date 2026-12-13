"""LangGraph workflow, job runner and event stream, driven by FakeOCR + FakeProvider (no Tesseract, no network)."""
from __future__ import annotations

import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from fixtures_gen import draw_invoice, to_png
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app import deps
from app.db.models import Base, Job, JobEvent, JobStage
from app.db.session import make_engine
from app.main import create_app
from app.processing.extract import RuleExtractor
from app.processing.ocr_base import FakeOCR
from app.processing.types import Word
from app.providers.fake import FakeProvider
from app.storage import LocalFileStore
from app.validators.base import ValidatorConfig
from app.workflow.graph import WorkflowDeps
from app.workflow.runner import JobRunner, create_job, fail_orphaned_jobs

H = 0.02


def layout(rows: list[list[tuple[str, float]]], y0: float = 0.05, dy: float = 0.04) -> list[Word]:
    out: list[Word] = []
    for i, row in enumerate(rows):
        y = y0 + i * dy
        for text, x in row:
            out.append(Word(text, (x, y, x + 0.012 * len(text) + 0.004, y + H), 0.96))
    return out


def invoice_words(total: str = "10,620.00") -> list[Word]:
    return layout([
        [("Mehta", 0.08), ("Traders", 0.2)],
        [("Invoice", 0.08), ("No:", 0.17), ("INV-2041", 0.22)],
        [("Date:", 0.08), ("14/03/2025", 0.15)],
        [("Description", 0.08), ("Qty", 0.55), ("Rate", 0.65), ("Amount", 0.8)],
        [("Steel", 0.08), ("bolts", 0.14), ("10", 0.55), ("300.00", 0.65), ("3,000.00", 0.8)],
        [("Copper", 0.08), ("wire", 0.16), ("20", 0.55), ("300.00", 0.65), ("6,000.00", 0.8)],
        [("Subtotal", 0.55), ("9,000.00", 0.8)],
        [("GST", 0.55), ("18%", 0.6), ("1,620.00", 0.8)],
        [("Total", 0.55), (total, 0.8)],
    ])


class Rig:
    def __init__(self, tmp: Path, *, inline: bool = True, words: list[Word] | None = None, file_db: bool = False, extractor: object | None = None,
                 timeout_s: float = 60.0) -> None:
        self.engine = make_engine(f"sqlite:///{tmp / 'w.db'}" if file_db else "sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = sessionmaker(self.engine, expire_on_commit=False)
        self.store = LocalFileStore(tmp / "store")
        w = words if words is not None else invoice_words()
        self.deps = WorkflowDeps(factory=self.factory, store=self.store, ocr=FakeOCR(w), ocr_alt=FakeOCR(w), extractor=extractor or RuleExtractor(),  # type: ignore[arg-type]
                                 provider=FakeProvider(), validator_cfg=ValidatorConfig.from_config(), timeout_s=timeout_s)
        self.runner = JobRunner(self.deps, inline=inline)
        self.app = create_app()
        self.app.dependency_overrides[deps.get_factory] = lambda: self.factory
        self.app.dependency_overrides[deps.get_store] = lambda: self.store
        self.app.dependency_overrides[deps.get_runner] = lambda: self.runner

    def upload(self, c: TestClient) -> str:
        r = c.post("/api/v1/documents", files=[("files", ("inv.png", to_png(draw_invoice()), "image/png"))])
        assert r.status_code == 201, r.text
        return str(r.json()[0]["id"])

    def events(self, doc_id: str) -> list[JobEvent]:
        with self.factory() as s:
            return list(s.scalars(select(JobEvent).where(JobEvent.document_id == doc_id).order_by(JobEvent.id)))

    def wait_done(self, doc_id: str, timeout: float = 20.0) -> None:
        end = time.time() + timeout
        while time.time() < end:
            if any(e.type in ("job_finished", "job_failed") for e in self.events(doc_id)):
                return
            time.sleep(0.05)
        raise AssertionError("job did not finish")


@pytest.fixture()
def rig(tmp_path: Path) -> Iterator[tuple[Rig, TestClient]]:
    r = Rig(tmp_path)
    with TestClient(r.app) as c:
        yield r, c


def test_workflow_runs_every_stage_in_order_and_persists_jobs(rig: tuple[Rig, TestClient]) -> None:
    r, c = rig
    doc = r.upload(c)
    ev = r.events(doc)
    assert ev[0].type == "job_started" and ev[-1].type == "job_finished"
    order = [e.stage for e in ev if e.type == "stage_changed" and e.state == "done"]
    assert order == ["uploaded", "ocr", "classification", "extraction", "error_detection", "source_verification", "recovery", "report"]  # recovery looked and found nothing to repair
    assert [e.id for e in ev] == sorted(e.id for e in ev)
    assert ev[-1].data == {"counts": {"verified": 14, "recovered": 0, "needs_review": 0}} and "14 of " in (ev[-1].detail or "")
    assert any(e.type == "field_extracted" and e.data and e.data["bbox"] for e in ev)
    with r.factory() as s:
        job = s.scalars(select(Job)).one()
        assert job.state == "completed" and job.started_at and job.ended_at and job.error is None
        assert {st.stage for st in s.scalars(select(JobStage))} >= {"ocr", "classification", "extraction", "error_detection", "source_verification", "report"}
    assert not [e for e in ev if e.type in ("failure_detected", "recovery_started")]  # clean image: nothing failed, so nothing was attempted
    assert [e.detail for e in ev if e.stage == "recovery" and e.state == "done"] == ["Nothing needed repair"]


def test_failures_route_to_the_recovery_stage_and_report_honestly(tmp_path: Path) -> None:
    r = Rig(tmp_path, words=invoice_words(total="10,720.00"))
    with TestClient(r.app) as c:
        doc = r.upload(c)
        ev = r.events(doc)
        kinds = [(e.type, e.stage, e.state) for e in ev]
        assert ("stage_changed", "recovery", "done") in kinds
        assert not any(k[0] == "recovery_started" for k in kinds)  # a wrong total printed on a clean page is not something re-reading can fix
        assert any(e.type == "validation_result" and e.data and e.data["key"] == "total" for e in ev)
        assert any(e.type == "needs_review" and e.data and e.data["key"] == "total" for e in ev)
        assert ev[-1].type == "job_finished" and ev[-1].data["counts"]["needs_review"] == 2  # type: ignore[index]


def test_node_failure_ends_with_job_failed_and_marks_the_stage(tmp_path: Path) -> None:
    class Boom:
        method = "boom"

        def extract(self, *a: object, **k: object) -> object:
            raise RuntimeError("extractor exploded")

    r = Rig(tmp_path, extractor=Boom())
    with TestClient(r.app) as c:
        doc = r.upload(c)
        ev = r.events(doc)
        assert ev[-1].type == "job_failed" and "extractor exploded" in (ev[-1].detail or "")
        assert any(e.type == "stage_changed" and e.stage == "extraction" and e.state == "failed" for e in ev)
        assert not any(e.stage == "error_detection" for e in ev)  # later stages never ran
        with r.factory() as s:
            job = s.scalars(select(Job)).one()
            assert job.state == "failed" and "extractor exploded" in (job.error or "")
        assert c.get(f"/api/v1/documents/{doc}").json()["processing"] is False


def test_time_budget_is_enforced(tmp_path: Path) -> None:
    r = Rig(tmp_path, timeout_s=-1.0)
    with TestClient(r.app) as c:
        ev = r.events(r.upload(c))
        assert [e.type for e in ev][:2] == ["job_started", "budget_warning"] and ev[-1].type == "job_failed"


def test_second_job_is_refused_while_one_is_active_and_orphans_are_failed(rig: tuple[Rig, TestClient]) -> None:
    r, c = rig
    doc = r.upload(c)
    with r.factory() as s:
        job = create_job(s, doc)  # queued, never run
        assert job.state == "queued"
    resp = c.post(f"/api/v1/documents/{doc}/process")
    assert resp.status_code == 409 and resp.json()["error"]["code"] == "job_in_progress"
    assert c.get(f"/api/v1/documents/{doc}").json()["processing"] is True
    with r.factory() as s:
        assert fail_orphaned_jobs(s) == 1
    last = r.events(doc)[-1]
    assert last.type == "job_failed" and "interrupted" in (last.detail or "").lower()
    assert c.post(f"/api/v1/documents/{doc}/process").status_code == 202  # can be processed again afterwards


def test_sse_stream_resume_and_json_fallback(rig: tuple[Rig, TestClient]) -> None:
    r, c = rig
    doc = r.upload(c)
    full = c.get(f"/api/v1/documents/{doc}/events", headers={"Accept": "text/event-stream"})
    assert full.headers["content-type"].startswith("text/event-stream")
    frames = [f for f in full.text.split("\n\n") if f.startswith("id: ")]
    ids = [int(f.split("\n")[0][4:]) for f in frames]
    assert ids == sorted(ids) and len(ids) == len(r.events(doc)) and '"type":"job_finished"' in frames[-1]
    resumed = c.get(f"/api/v1/documents/{doc}/events", headers={"Accept": "text/event-stream", "Last-Event-ID": str(ids[3])})
    assert [int(f.split("\n")[0][4:]) for f in resumed.text.split("\n\n") if f.startswith("id: ")] == ids[4:]  # exactly the missed events
    polled = c.get(f"/api/v1/documents/{doc}/events", params={"after": ids[5]}, headers={"Accept": "application/json"}).json()
    assert [e["seq"] for e in polled] == ids[6:] and polled[-1]["type"] == "job_finished"
    assert c.get("/api/v1/documents/nope/events").status_code == 404


def test_no_job_means_204_so_the_browser_stops_retrying(tmp_path: Path) -> None:
    r = Rig(tmp_path)
    with TestClient(r.app) as c:
        resp = c.post("/api/v1/documents", files=[("files", ("a.png", to_png(draw_invoice()), "image/png"))], data={"auto_process": "false"})
        doc = resp.json()[0]["id"]
        assert c.get(f"/api/v1/documents/{doc}/events", headers={"Accept": "text/event-stream"}).status_code == 204


def test_heartbeat_is_sent_while_a_job_is_quiet(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import app.api.routes_misc as rm

    monkeypatch.setattr(rm, "load_yaml_config", lambda: {"sse": {"heartbeat_s": 0.05, "poll_interval_s": 0.02, "max_stream_s": 0.4}})
    r = Rig(tmp_path)
    with TestClient(r.app) as c:
        resp = c.post("/api/v1/documents", files=[("files", ("a.png", to_png(draw_invoice()), "image/png"))], data={"auto_process": "false"})
        doc = resp.json()[0]["id"]
        with r.factory() as s:
            job = create_job(s, doc)
            job.state = "running"
            s.add(JobEvent(document_id=doc, job_id=job.id, type="job_started", detail="Job started"))
            s.commit()
        body = c.get(f"/api/v1/documents/{doc}/events", headers={"Accept": "text/event-stream"}).text
        assert "event: heartbeat" in body and "job_started" in body and "job_finished" not in body


def test_threaded_runner_with_a_file_database_streams_progress(tmp_path: Path) -> None:
    r = Rig(tmp_path, inline=False, file_db=True)
    with TestClient(r.app) as c:
        docs = [r.upload(c) for _ in range(3)]  # three jobs, two workers
        assert all(c.get(f"/api/v1/documents/{d}").json()["status"] in ("needs_review", "partially_verified", "verified") for d in docs)
        for d in docs:
            r.wait_done(d)
        for d in docs:
            ev = r.events(d)
            assert ev[0].type == "job_started" and ev[-1].type == "job_finished"
            assert c.get(f"/api/v1/documents/{d}").json()["counts"]["verified"] == 14
        r.runner.shutdown()
