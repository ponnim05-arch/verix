"""`python -m eval.datasets` writes the synthetic manifest (idempotent for a fixed seed)."""
from __future__ import annotations

import argparse

from eval.datasets.build import build_manifest, save_manifest

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="synth-v1")
    ap.add_argument("--seed", type=int, default=20260101)
    ap.add_argument("--n-clean", type=int, default=400)
    ap.add_argument("--n-faulted", type=int, default=400)
    a = ap.parse_args()
    print(save_manifest(build_manifest(a.name, seed=a.seed, n_clean=a.n_clean, n_faulted=a.n_faulted)))
