"""`make figures`: draw the figures for a saved run from its `metrics.json`. Nothing is computed here; every plotted number is read from the file.

Colours are the UI tokens. The baselines are deliberately neutral (they are the reference, not the result) so every series also has its own
marker and a direct label: identity never rests on colour alone.
"""
from __future__ import annotations

import argparse
import json
import textwrap
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import MultipleLocator  # noqa: E402

from eval.runners.harness import RESULTS_DIR  # noqa: E402

INK, INK2, INK3, LINE = "#0b1b33", "#2a3b55", "#5b6b82", "#e3e7ed"
STYLE = {"A": {"color": "#7f8ca0", "marker": "s", "name": "A  single pass"}, "B": {"color": "#9a5b00", "marker": "^", "name": "B  blind retry"},
         "C": {"color": "#2457e6", "marker": "o", "name": "C  VERIX"}, "D": {"color": "#00897b", "marker": "D", "name": "D  VERIX, learned"},
         # ablation variants; the five-colour set passes the palette validator (chroma, CVD separation, contrast) and every series also has its own marker
         "C_random": {"color": "#c4311f", "marker": "v", "name": "C-random  rules diagnosis, random action"},
         "D_diag": {"color": "#8a5cc2", "marker": "P", "name": "D-diag  learned diagnosis, rule policy"},
         "D_pol": {"color": "#b87500", "marker": "X", "name": "D-pol  rules diagnosis, learned policy"}}


def _setup() -> None:
    plt.rcParams.update({"font.size": 11, "axes.edgecolor": LINE, "axes.labelcolor": INK2, "xtick.color": INK3, "ytick.color": INK3, "text.color": INK,
                         "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": LINE, "grid.linewidth": 0.8, "figure.dpi": 100})


def latest_run(kind: str | None = None) -> Path:
    runs = sorted(p for p in RESULTS_DIR.iterdir() if (p / "metrics.json").exists() and (kind is None or p.name.startswith(kind)))
    if not runs:
        raise SystemExit("No saved run found in eval/results/. Run `make eval-pilot` first.")
    return runs[-1]


def _footer(fig: Any, manifest: dict[str, Any]) -> None:
    d = manifest["dataset"]
    note = f"{d['n_cases']} synthetic documents ({d['n_clean']} clean, {d['n_faulted']} faulted), {d['split']} split. Run {manifest['run_id']}. 95% bootstrap intervals over documents."
    if manifest["kind"] == "pilot":
        note = "PILOT on the dev split, not a result. " + note
    width = max(40, int(fig.get_figwidth() * 13))
    fig.text(0.01, 0.01, textwrap.fill(note, width), fontsize=8, color=INK3, ha="left", va="bottom")


def _pct(x: float | None) -> float:
    return 100 * x if x is not None else float("nan")


def fig_silent_failure(m: dict[str, Any], man: dict[str, Any], out: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
    for ax, name in zip(axes, ("clean", "faulted"), strict=True):
        sub = m["subsets"].get(name)
        ax.set_title(f"{name.capitalize()} documents" + (f" (n={sub['n_cases']})" if sub else ""), fontsize=11, loc="left", color=INK2)
        if not sub:
            continue
        for y, s in enumerate(reversed(m["systems"])):
            d = sub["systems"][s]["silent_failure_rate"]
            if d["estimate"] is None:
                continue
            st = STYLE[s]
            lo, hi = _pct(d["lo"] if d["lo"] is not None else d["estimate"]), _pct(d["hi"] if d["hi"] is not None else d["estimate"])
            ax.plot([lo, hi], [y, y], color=st["color"], lw=2, solid_capstyle="round", zorder=2)
            ax.plot(_pct(d["estimate"]), y, st["marker"], color=st["color"], ms=9, mec="white", mew=1.5, zorder=3)
            ax.annotate(f"{_pct(d['estimate']):.1f}%", (hi, y), xytext=(8, 0), textcoords="offset points", va="center", fontsize=10, color=INK)
        ax.set_xlim(left=0)
        ax.set_xlabel("Silent failure rate (% of outputs)")
        ax.set_yticks(range(len(m["systems"])), [STYLE[s]["name"] for s in reversed(m["systems"])])
        ax.grid(axis="y", visible=False)
    fig.suptitle("Wrong values handed on without a person looking", x=0.01, ha="left", fontsize=13, color=INK)
    fig.tight_layout(rect=(0, 0.06, 1, 0.95))
    _footer(fig, man)
    fig.savefig(out, dpi=200)
    plt.close(fig)


def fig_risk_coverage(m: dict[str, Any], man: dict[str, Any], out: Path) -> None:
    fig, ax = plt.subplots(figsize=(7, 4.4))
    for key, rc in m["risk_coverage"].items():
        pts = rc["points"]
        if not pts:
            continue
        s = key[0]
        gate = key.endswith("_gate_first")
        st = STYLE[s]
        # A is drawn widest and underneath: when A and B accept the same outputs their curves coincide and the wider one must stay visible.
        lw = {"A": 4.2, "B": 2.4, "C": 2.2, "D": 1.6}[s]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=st["color"], lw=lw, ls="--" if gate else "-", zorder={"A": 1, "B": 2, "C": 3, "D": 4}[s],
                label=f"{st['name']}" + (" (gate's accepts first)" if gate else ""))
    ax.set_xlabel("Coverage: share of outputs accepted without review")
    ax.set_ylabel("Accuracy of the accepted outputs")
    ax.set_xlim(0, 1.02)
    ax.set_ylim(top=1.003)
    ax.yaxis.set_major_locator(MultipleLocator(0.01))
    ax.legend(frameon=False, loc="lower left", fontsize=9)
    ax.set_title("Risk–coverage: ranked by extraction confidence", loc="left", fontsize=12, color=INK)
    fig.tight_layout(rect=(0, 0.10, 1, 1))
    _footer(fig, man)
    fig.savefig(out, dpi=200)
    plt.close(fig)


def fig_by_fault(m: dict[str, Any], man: dict[str, Any], out: Path) -> None:
    names = sorted(k for k in m["subsets"] if k.startswith("fault:"))
    if not names:
        return
    fig, ax = plt.subplots(figsize=(8, 0.62 * len(names) + 1.8))
    offs = {s: (i - (len(m["systems"]) - 1) / 2) * 0.22 for i, s in enumerate(m["systems"])}
    for y, k in enumerate(names):
        for s in m["systems"]:
            d = m["subsets"][k]["systems"][s]["silent_failure_rate"]
            if d["estimate"] is None:
                continue
            st = STYLE[s]
            lo, hi = _pct(d["lo"] if d["lo"] is not None else d["estimate"]), _pct(d["hi"] if d["hi"] is not None else d["estimate"])
            ax.plot([lo, hi], [y + offs[s]] * 2, color=st["color"], lw=1.6, zorder=2)
            ax.plot(_pct(d["estimate"]), y + offs[s], st["marker"], color=st["color"], ms=7, mec="white", mew=1.2, zorder=3, label=st["name"] if y == 0 else None)
    ax.set_yticks(range(len(names)), [f"{k[6:].replace('_', ' ')} (n={m['subsets'][k]['n_cases']})" for k in names])
    ax.invert_yaxis()
    ax.set_xlim(left=0)
    ax.set_xlabel("Silent failure rate (% of outputs)")
    ax.grid(axis="y", visible=False)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=len(m["systems"]), fontsize=9)
    ax.set_title("By fault type (small groups: wide intervals)", loc="left", fontsize=12, color=INK)
    fig.tight_layout(rect=(0, 0.10, 1, 1))
    _footer(fig, man)
    fig.savefig(out, dpi=200)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=None, help="a run directory name in eval/results (default: the latest)")
    ap.add_argument("--kind", default=None, choices=["pilot", "full", "ablation"])
    a = ap.parse_args()
    run = RESULTS_DIR / a.run if a.run else latest_run(a.kind)
    m, man = json.loads((run / "metrics.json").read_text()), json.loads((run / "manifest.json").read_text())
    _setup()
    out = run / "figures"
    out.mkdir(exist_ok=True)
    fig_silent_failure(m, man, out / "silent_failure.png")
    fig_risk_coverage(m, man, out / "risk_coverage.png")
    fig_by_fault(m, man, out / "by_fault.png")
    print(f"Figures written to {out}")


if __name__ == "__main__":
    main()
