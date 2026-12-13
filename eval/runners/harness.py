"""Run an evaluation and save everything needed to reproduce and audit it.

Output of one run, in `eval/results/<run_id>/`:
  manifest.json   commit, config hash, model and tool versions, seeds, dataset hash, split, systems, hashes of the other files
  cases.jsonl     one line per document: the fault record, and per system the per-field observations
  metrics.json    every metric with its 95% interval, paired comparisons, risk-coverage points
  tables.md       the same numbers as readable tables (generated from metrics.json)

Numbers in docs, figures and the UI must come from a `metrics.json` of a saved run (CLAUDE.md rule 5).
"""
from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from eval.datasets.build import Case, canonical_json, cases_of, load_manifest, page_for, sha256
from eval.metrics.analysis import analyse
from eval.runners.engine import ALL_SYSTEMS, SYSTEMS, check_fairness, run_system
from eval.runners.tables import render_tables

REPO = Path(__file__).resolve().parents[2]
RESULTS_DIR = REPO / "eval" / "results"
# The pilot may only touch `dev` (thresholds are tuned there); reported numbers only come from `test` (PRD 11.3).
ALLOWED_SPLIT = {"pilot": "dev", "full": "test", "ablation": "test"}


def _git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ""


def git_state() -> dict[str, Any]:
    status = _git("status", "--porcelain", "--untracked-files=no")
    return {"commit": _git("rev-parse", "HEAD") or None, "branch": _git("rev-parse", "--abbrev-ref", "HEAD") or None, "dirty": bool(status),
            "diff_sha256": sha256(_git("diff", "HEAD").encode()) if status else None}


def tool_versions() -> dict[str, str]:
    import cv2
    import numpy  # noqa: E401, I001
    import PIL

    from app.deps import get_ocr, get_ocr_alt
    ocr, alt = get_ocr(), get_ocr_alt()
    ver = getattr(type(ocr), "version", lambda: "")()
    return {"python": sys.version.split()[0], "platform": platform.platform(), "ocr_primary": f"{ocr.name} {ver}", "ocr_secondary": f"{alt.name} {ver}",
            "numpy": numpy.__version__, "pillow": PIL.__version__, "opencv": cv2.__version__, "cpus": str(os.cpu_count())}


def learned_model_hashes() -> dict[str, str]:
    """System D's saved models by hash, so a run says exactly which trained components it used."""
    from app.healing.learned import learning_config, model_dir
    cfg = learning_config()
    return {n: sha256((model_dir() / str(cfg[k])).read_bytes()) for k, n in (("diagnosis_model", "diagnosis"), ("policy_model", "policy"))}


def _init_worker() -> None:
    os.environ["OMP_THREAD_LIMIT"] = "1"  # one Tesseract thread per worker: parallelism comes from documents, not threads


def _work(args: tuple[Case, tuple[str, ...]]) -> dict[str, Any]:
    case, systems = args
    png, fault_rec = page_for(case)  # raises DatasetDriftError when this machine renders a different page than the manifest recorded
    out: dict[str, Any] = {"case_id": case.case_id, "split": case.split, "fault": case.fault, "fault_params": (fault_rec or {}).get("params"), "systems": {}}
    for s in systems:
        r = run_system(png, s, case.truth, filename=f"{case.case_id}.png", seed=int(sha256(case.case_id.encode())[:8], 16))
        out["systems"][s] = {"records": r["records"], "latency_s": round(r["latency_s"], 3), "cost_usd": r["cost_usd"], "recovery_runs": r["recovery_runs"], "recovery_s": r["recovery_s"], "error": r["error"]}
    return out


def outcome_hash(cases: list[dict[str, Any]]) -> str:
    """Hash of everything except wall-clock time: two runs of the same code, config and dataset must agree on it."""
    stripped = [{"case_id": c["case_id"], "systems": {s: {"records": v["records"], "cost_usd": v["cost_usd"], "error": v["error"]} for s, v in sorted(c["systems"].items())}}
                for c in cases]
    return sha256(canonical_json(stripped).encode())


def run_eval(kind: str, *, dataset: str = "synth-v1", n_clean: int | None = None, n_faulted: int | None = None, systems: tuple[str, ...] = SYSTEMS,
             workers: int | None = None, resamples: int = 10_000, seed: int = 20260101, out_root: Path = RESULTS_DIR, split: str | None = None) -> Path:
    from app.config import get_settings, load_yaml_config
    split = split or ALLOWED_SPLIT[kind]
    if split != ALLOWED_SPLIT[kind]:
        raise ValueError(f"`{kind}` runs only on the `{ALLOWED_SPLIT[kind]}` split. Thresholds are tuned on dev and numbers are reported on test, never the other way round.")
    cfg = load_yaml_config()
    check_fairness(cfg)
    if unknown := [x for x in systems if x not in ALL_SYSTEMS]:
        raise ValueError(f"Unknown systems: {unknown}")
    manifest_ds = load_manifest(dataset)
    cases = cases_of(manifest_ds, split, n_clean=n_clean, n_faulted=n_faulted)
    if not cases:
        raise ValueError("No cases selected.")
    started = datetime.now(UTC)
    t0 = time.perf_counter()
    n_workers = workers or max(1, (os.cpu_count() or 2) - 0)
    with ProcessPoolExecutor(max_workers=n_workers, initializer=_init_worker) as pool:
        results = list(pool.map(_work, [(c, systems) for c in cases], chunksize=1))
    wall = time.perf_counter() - t0
    metrics = analyse(results, systems, resamples=resamples, seed=seed)
    run_id = f"{kind}-{started.strftime('%Y%m%dT%H%M%SZ')}-{outcome_hash(results)[:8]}"
    out = out_root / run_id
    out.mkdir(parents=True, exist_ok=False)
    cases_text = "".join(json.dumps(c, sort_keys=True, separators=(",", ":")) + "\n" for c in results)
    (out / "cases.jsonl").write_text(cases_text)
    metrics_text = json.dumps(metrics, indent=1, sort_keys=True) + "\n"
    (out / "metrics.json").write_text(metrics_text)
    tables = render_tables(metrics, title=run_id)
    (out / "tables.md").write_text(tables)
    manifest = {
        "run_id": run_id, "kind": kind, "started_at": started.isoformat(), "wall_seconds": round(wall, 1),
        "git": git_state(), "config": {"path": str(get_settings().config_path.relative_to(REPO)) if get_settings().config_path.is_relative_to(REPO) else str(get_settings().config_path),
                                       "sha256": sha256(canonical_json(cfg).encode()), "healing": cfg.get("healing"), "detector": cfg.get("detector"), "validators": cfg.get("validators")},
        "models": {"provider": cfg.get("provider"), "extractor": "rules (RuleExtractor)", "vlm_enabled": bool(cfg.get("healing", {}).get("vlm_enabled")),
                   "note": "No language model is called in this run: extraction is rule-based and the vision action is off, so model cost is 0."},
        "learned_models": learned_model_hashes() if any(x in systems for x in ("D", "D_diag", "D_pol")) else None,
        "tools": tool_versions(),
        "dataset": {"name": dataset, "dataset_hash": manifest_ds["dataset_hash"], "generator": manifest_ds["generator"], "synthetic": manifest_ds["synthetic"], "split": split,
                    "n_cases": len(cases), "n_clean": sum(1 for c in cases if not c.faulted), "n_faulted": sum(1 for c in cases if c.faulted)},
        "seeds": {"dataset": manifest_ds["seed"], "bootstrap": seed, "fault_seeds": "per case, in cases.jsonl via the dataset manifest"},
        "systems": list(systems), "repetitions": 1,
        "repetitions_note": "OCR, extraction and validation are deterministic and no model is called, so repeated runs add nothing. Repetitions are required once a non-deterministic provider is used.",
        "stats": {"bootstrap_resamples": resamples, "interval": "95% percentile, resampling documents", "tests": "McNemar exact, Wilcoxon signed-rank, Holm per subset"},
        "outcome_sha256": outcome_hash(results),
        "files": {"cases.jsonl": sha256(cases_text.encode()), "metrics.json": sha256(metrics_text.encode()), "tables.md": sha256(tables.encode())},
        "caveats": ["Synthetic invoices rendered from a generator; faults cover category F1 only. Results do not describe real documents.",
                    "Latency is wall-clock time under parallel workers, so it is noisy and excluded from `outcome_sha256`."] + (
                   ["This is a pilot on the dev split: use it to debug the harness, not as a result."] if kind == "pilot" else []),
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    return out
