"""Dataset manifests and splits (TRD 15.1). Only the manifest is committed: images are re-derived from `content_seed` and verified by hash.

A *document* is one base invoice. It belongs to exactly one split and carries at most one fault, so no split ever contains two
perturbations of the same document (PRD 11.3). Splits are stratified by fault and severity with a fixed seed.
"""
from __future__ import annotations

import hashlib
import json
import random
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.faults.catalog import FAULTS, SEVERITIES, apply_image_fault
from eval.datasets.synth import GENERATOR_VERSION, make_spec, render_png

SPLITS = ("dev", "train", "test")
SPLIT_FRACTIONS = {"dev": 0.2, "train": 0.4, "test": 0.4}
MANIFEST_DIR = Path(__file__).resolve().parent / "manifests"
FAULT_GRID = tuple((f, s) for f in sorted(FAULTS) for s in SEVERITIES)


class DatasetDriftError(RuntimeError):
    """The page re-rendered on this machine differs from the manifest (fonts or library versions changed)."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


@dataclass(frozen=True)
class Case:
    case_id: str
    split: str
    content_seed: int
    fault: dict[str, Any] | None   # {"fault", "severity", "seed", "category"} or None for a clean page
    truth: dict[str, Any]
    image_sha256: str              # the page that is processed (after the fault)

    @property
    def faulted(self) -> bool:
        return self.fault is not None


def render_case(content_seed: int, fault: dict[str, Any] | None) -> tuple[bytes, dict[str, Any] | None]:
    """The page for a case and the ground-truth fault record (parameters included)."""
    png = render_png(make_spec(content_seed))
    if fault is None:
        return png, None
    out, rec = apply_image_fault(png, fault["fault"], seed=int(fault["seed"]), severity=fault["severity"])
    return out, rec.as_dict() | {"severity": fault["severity"]}


def _assign_splits(strata: dict[str, list[int]], seed: int) -> dict[int, str]:
    """Within each stratum, shuffle with the seed and cut by the split fractions, so every split sees every fault and severity."""
    rng = random.Random(seed)
    out: dict[int, str] = {}
    for key in sorted(strata):
        ids = sorted(strata[key])
        rng.shuffle(ids)
        n = len(ids)
        n_dev, n_train = round(n * SPLIT_FRACTIONS["dev"]), round(n * SPLIT_FRACTIONS["train"])
        for i, idx in enumerate(ids):
            out[idx] = "dev" if i < n_dev else "train" if i < n_dev + n_train else "test"
    return out


def build_manifest(name: str, *, seed: int, n_clean: int, n_faulted: int, hash_pages: bool = True) -> dict[str, Any]:
    """Plan `n_clean + n_faulted` documents, render each once to record the hash of the processed page, and split by document."""
    rng = random.Random(seed)
    plan: list[tuple[int, dict[str, Any] | None, str]] = []  # (content_seed, fault, stratum)
    for _ in range(n_clean):
        plan.append((rng.randrange(10**9), None, "clean"))
    combos = [FAULT_GRID[i % len(FAULT_GRID)] for i in range(n_faulted)]
    rng.shuffle(combos)
    for fault, sev in combos:
        plan.append((rng.randrange(10**9), {"fault": fault, "severity": sev, "seed": rng.randrange(10**9), "category": FAULTS[fault].category}, f"{fault}/{sev}"))
    strata: dict[str, list[int]] = defaultdict(list)
    for idx, (_cs, _f, st) in enumerate(plan):
        strata[st].append(idx)
    split_of = _assign_splits(strata, seed)
    cases = []
    for idx, (cs, fault_spec, _st) in enumerate(plan):
        digest = sha256(render_case(cs, fault_spec)[0]) if hash_pages else ""  # rendering every page is the slow part; tests of splits skip it
        cases.append({"case_id": f"{name}-{idx:04d}", "split": split_of[idx], "content_seed": cs, "fault": fault_spec, "truth": make_spec(cs).truth(), "image_sha256": digest})
    body = {"name": name, "generator": GENERATOR_VERSION, "seed": seed, "n_clean": n_clean, "n_faulted": n_faulted, "synthetic": True,
            "fault_grid": [list(x) for x in FAULT_GRID], "split_fractions": SPLIT_FRACTIONS, "cases": cases}
    return body | {"dataset_hash": sha256(canonical_json(body).encode())}


def save_manifest(m: dict[str, Any], directory: Path = MANIFEST_DIR) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{m['name']}.json"
    path.write_text(json.dumps(m, indent=1, sort_keys=True) + "\n")
    return path


def load_manifest(name: str, directory: Path = MANIFEST_DIR) -> dict[str, Any]:
    m = json.loads((directory / f"{name}.json").read_text())
    body = {k: v for k, v in m.items() if k != "dataset_hash"}
    if sha256(canonical_json(body).encode()) != m["dataset_hash"]:
        raise ValueError(f"Manifest {name} was edited: its hash no longer matches.")
    return m  # type: ignore[no-any-return]


def cases_of(m: dict[str, Any], split: str, *, n_clean: int | None = None, n_faulted: int | None = None) -> list[Case]:
    """The cases of one split, in manifest order. `n_clean`/`n_faulted` take the first N of each kind (the pilot uses 30 and 30)."""
    if split not in SPLITS:
        raise ValueError(f"Unknown split: {split}")
    out: list[Case] = []
    counts = {"clean": 0, "faulted": 0}
    limits = {"clean": n_clean, "faulted": n_faulted}
    for c in m["cases"]:
        if c["split"] != split:
            continue
        kind = "faulted" if c["fault"] else "clean"
        if limits[kind] is not None and counts[kind] >= int(limits[kind] or 0):
            continue
        counts[kind] += 1
        out.append(Case(c["case_id"], c["split"], c["content_seed"], c["fault"], c["truth"], c["image_sha256"]))
    return out


def page_for(case: Case) -> tuple[bytes, dict[str, Any] | None]:
    """Re-render a case and check it is the page the manifest describes."""
    png, rec = render_case(case.content_seed, case.fault)
    if sha256(png) != case.image_sha256:
        raise DatasetDriftError(f"{case.case_id}: the rendered page differs from the manifest (fonts or library versions changed).")
    return png, rec


def split_overlap(m: dict[str, Any]) -> set[int]:
    """Content seeds that appear in more than one split. Must be empty."""
    seen: dict[int, str] = {}
    dup: set[int] = set()
    for c in m["cases"]:
        if c["content_seed"] in seen and seen[c["content_seed"]] != c["split"]:
            dup.add(c["content_seed"])
        seen[c["content_seed"]] = c["split"]
    return dup
