"""Log recovery episodes for training (P9). One episode is one field that the gate held back on its first reading.

For every such field the log keeps the signals the diagnosis sees, the rules' category, the true cause (from the injected fault, or from the page
not printing the field), and what each recovery action would have achieved if it had been the one tried. The achieved outcome comes from running
the real healing loop once per action (diagnosis off, one forced action), then reading the gate's verdict and comparing the final value with the
ground truth. Ground truth is used only here, to label training data; it never reaches the product at inference time.

Splits: `train` fits the models, `dev` tunes and checks them. `test` is refused: it is for the final reporting run (PRD 11.3).
"""
from __future__ import annotations

import argparse
import json
import os
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Field, RecoveryAttempt
from app.healing.policy import ForcedPolicy
from app.workflow.graph import WorkflowDeps
from eval.datasets.build import Case, canonical_json, cases_of, load_manifest, page_for, sha256
from eval.metrics.truth import canon  # noqa: F401  (re-exported for callers that compare values)
from eval.runners.engine import run_system
from eval.runners.harness import RESULTS_DIR, _init_worker, git_state

ACTIONS = ("R1_preprocess_reocr", "R2_alt_ocr_engine")  # what can run for F1 here: R3 (vision) is off and the PDF actions do not apply to images
ALLOWED = ("train", "dev")


def _attempts_by_ref(session: Session, doc_id: str) -> dict[str, dict[str, float]]:
    """Time and cost each field spent in recovery. A run serves several fields at once, so its time and cost are split among them."""
    fields = {f.id: f for f in session.scalars(select(Field).where(Field.document_id == doc_id))}
    rows = list(session.scalars(select(RecoveryAttempt).where(RecoveryAttempt.field_id.in_(list(fields) or ["-"])).order_by(RecoveryAttempt.id)))
    group: dict[Any, int] = defaultdict(int)
    for a in rows:
        group[(a.action, a.started_at)] += 1
    out: dict[str, dict[str, float]] = {}
    for a in rows:
        f = fields[a.field_id]
        ref = f.key if f.row_no is None else f"r{f.row_no}.{f.key}"
        o = out.setdefault(ref, {"latency_s": 0.0, "cost_usd": 0.0, "attempts": 0.0})
        o["latency_s"] += (a.latency_ms or 0) / 1000 / group[(a.action, a.started_at)]
        o["cost_usd"] += a.cost_usd
        o["attempts"] += 1
    return out


def episode(case: Case) -> dict[str, Any]:
    png, _fault = page_for(case)
    first_events: list[dict[str, Any]] = []
    by_action: dict[str, dict[str, Any]] = {}
    for action in ACTIONS:
        events: list[dict[str, Any]] = []

        def configure(wd: WorkflowDeps, action: str = action, events: list[dict[str, Any]] = events) -> None:
            def collect(ev: dict[str, Any]) -> None:
                events.append({"ref": ev["key"] if ev["row_no"] is None else f"r{ev['row_no']}.{ev['key']}", "attempt_index": ev["attempt_index"],
                               "signals": ev["signals"].flat(), "rules": ev["rules"].category})

            wd.policy, wd.diagnose, wd.on_diagnosis = ForcedPolicy(action), False, collect

        r = run_system(png, "C", case.truth, filename=f"{case.case_id}.png", configure=configure, inspect=_attempts_by_ref)
        by_action[action] = {"records": {x["ref"]: x for x in r["records"] if "ref" in x}, "spent": r["extra"] or {}, "error": r["error"]}
        if not first_events:
            first_events = [e for e in events if e["attempt_index"] == 0]
    fields: list[dict[str, Any]] = []
    for e in first_events:
        ref = e["ref"]
        base = by_action[ACTIONS[0]]["records"].get(ref)
        if base is None:
            continue
        truth = base["truth"]
        label = "F5" if truth is None else (case.fault["category"] if case.fault else "NONE")
        outcomes: dict[str, Any] = {}
        for a in ACTIONS:
            rec = by_action[a]["records"].get(ref)
            spent = by_action[a]["spent"].get(ref, {})
            outcomes[a] = {"status": rec["status"] if rec else "absent", "correct": bool(rec and rec["value"] == truth and rec["status"] == "recovered"),
                           "latency_s": round(spent.get("latency_s", 0.0), 4), "cost_usd": spent.get("cost_usd", 0.0)}
        fields.append({"ref": ref, "key": base["key"], "slot": base["slot"], "truth_present": truth is not None, "first_value_correct": base["first_value"] == truth,
                       "first_status": base["first_status"], "signals": e["signals"], "rules": e["rules"], "label": label, "outcomes": outcomes})
    return {"case_id": case.case_id, "split": case.split, "fault": case.fault, "fields": fields,
            "errors": {a: v["error"] for a, v in by_action.items() if v["error"]}}


def log_episodes(split: str, *, dataset: str = "synth-v1", n_clean: int | None = None, n_faulted: int | None = None, workers: int | None = None,
                 out_root: Path = RESULTS_DIR) -> Path:
    if split not in ALLOWED:
        raise ValueError(f"Episodes are logged on {ALLOWED} only. The `{split}` split is for the final reporting run.")
    from app.config import load_yaml_config
    cfg = load_yaml_config()
    ds = load_manifest(dataset)
    cases = cases_of(ds, split, n_clean=n_clean, n_faulted=n_faulted)
    started = datetime.now(UTC)
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=workers or (os.cpu_count() or 2), initializer=_init_worker) as pool:
        eps = list(pool.map(episode, cases, chunksize=1))
    text = "".join(json.dumps(e, sort_keys=True, separators=(",", ":")) + "\n" for e in eps)
    run_id = f"episodes-{split}-{started.strftime('%Y%m%dT%H%M%SZ')}-{sha256(text.encode())[:8]}"
    out = out_root / run_id
    out.mkdir(parents=True, exist_ok=False)
    (out / "episodes.jsonl").write_text(text)
    n_fields = sum(len(e["fields"]) for e in eps)
    manifest = {"run_id": run_id, "kind": "episodes", "started_at": started.isoformat(), "wall_seconds": round(time.perf_counter() - t0, 1), "git": git_state(),
                "config_sha256": sha256(canonical_json(cfg).encode()), "dataset": {"name": dataset, "dataset_hash": ds["dataset_hash"], "split": split, "n_cases": len(cases)},
                "actions": list(ACTIONS), "n_fields": n_fields, "labels": {k: sum(1 for e in eps for f in e["fields"] if f["label"] == k) for k in ("F1", "F5", "NONE")},
                "episodes_sha256": sha256(text.encode()),
                "note": "Labels use the ground truth and exist only to train and check the learned components. Synthetic data, F1 faults only."}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Log recovery episodes (train or dev split).")
    ap.add_argument("--split", default="train", choices=ALLOWED)
    ap.add_argument("--n-clean", type=int, default=None)
    ap.add_argument("--n-faulted", type=int, default=None)
    ap.add_argument("--workers", type=int, default=None)
    a = ap.parse_args()
    print(f"Saved {log_episodes(a.split, n_clean=a.n_clean, n_faulted=a.n_faulted, workers=a.workers)}")


if __name__ == "__main__":
    main()
