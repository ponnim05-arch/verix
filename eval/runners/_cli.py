from __future__ import annotations

import argparse
from pathlib import Path

from eval.runners.harness import run_eval


def main(kind: str, *, default_clean: int | None, default_faulted: int | None, default_systems: str = "A,B,C") -> None:
    ap = argparse.ArgumentParser(description=f"Run the {kind} evaluation (Systems A, B and C; D optional).")
    ap.add_argument("--dataset", default="synth-v1")
    ap.add_argument("--n-clean", type=int, default=default_clean)
    ap.add_argument("--n-faulted", type=int, default=default_faulted)
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--resamples", type=int, default=10_000)
    ap.add_argument("--systems", default=default_systems, help="comma-separated; add D once `make learn` has trained its models")
    a = ap.parse_args()
    out: Path = run_eval(kind, dataset=a.dataset, n_clean=a.n_clean, n_faulted=a.n_faulted, workers=a.workers, resamples=a.resamples,
                         systems=tuple(x.strip() for x in a.systems.split(",") if x.strip()))
    print(f"Saved {out}")
    print((out / "tables.md").read_text())
