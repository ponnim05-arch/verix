"""Builds docs/RESULTS.md from saved run directories. Every number in the file is read from a run's `metrics.json` or `manifest.json`; nothing is typed in.

The hypothesis verdicts follow the decision rules in docs/ASSUMPTIONS.md A14, which were written before the test split was run.

    python -m eval.reports.results_md --full <run> --repeat <run> --ablation <run>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from eval.runners.harness import RESULTS_DIR
from eval.runners.tables import LABELS, cell

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "docs" / "RESULTS.md"
NAMES = {"A": "A single pass", "B": "B blind retry", "C": "C VERIX (rules)", "D": "D VERIX (learned)", "C_random": "C-random", "D_diag": "D-diag", "D_pol": "D-pol"}


class Run:
    def __init__(self, name: str) -> None:
        self.dir = RESULTS_DIR / name
        self.name = name
        self.m: dict[str, Any] = json.loads((self.dir / "metrics.json").read_text())
        self.man: dict[str, Any] = json.loads((self.dir / "manifest.json").read_text())

    def metric(self, subset: str, system: str, metric: str) -> dict[str, Any]:
        out: dict[str, Any] = self.m["subsets"][subset]["systems"][system][metric]
        return out

    def count(self, subset: str, system: str, key: str) -> int:
        return int(self.m["subsets"][subset]["systems"][system]["counts"][key])

    def diff(self, subset: str, first: str, second: str, metric: str) -> dict[str, Any]:
        for r in self.m["comparisons"][subset]:
            if r["first"] == first and r["second"] == second:
                d: dict[str, Any] = r["differences"][metric]
                return d
        raise KeyError(f"{first} vs {second} not in {self.name}")

    def tests(self, subset: str, first: str, second: str) -> dict[str, Any]:
        for r in self.m["comparisons"][subset]:
            if r["first"] == first and r["second"] == second:
                t: dict[str, Any] = r["tests"]
                return t
        raise KeyError(f"{first} vs {second} not in {self.name}")


def shown_lower(d: dict[str, Any]) -> bool:
    return d["hi"] is not None and d["hi"] < 0


def shown_higher(d: dict[str, Any]) -> bool:
    return d["lo"] is not None and d["lo"] > 0


def verdicts(r: Run) -> dict[str, tuple[str, str]]:
    """(verdict, one-sentence reason with the numbers) for H1 to H4, by the A14 rules."""
    out: dict[str, tuple[str, str]] = {}
    # H1: silent failure rate of C below A and below B, interval excluding zero.
    parts, ok = [], True
    for base in ("A", "B"):
        d = r.diff("all", base, "C", "silent_failure_rate")
        ok &= shown_lower(d)
        parts.append(f"C minus {base}: {cell('silent_failure_rate', d)}")
    sub = "; ".join(parts)
    out["H1"] = ("supported" if ok else "not supported", f"Silent failure rate, all test documents ({sub}).")
    # H2: C resolves more recoverable failures per recovery second than B, and its recovery success rate is not lower.
    d_res = r.diff("all", "B", "C", "resolved_per_recovery_s")
    d_succ = r.diff("all", "B", "C", "recovery_success_rate")
    higher = shown_higher(d_res)
    not_lower = d_succ["estimate"] is not None and d_succ["estimate"] >= 0
    verdict = "supported" if higher and not_lower else "not supported"
    out["H2"] = (verdict, f"Recoverable failures resolved per recovery second, C minus B: {cell('resolved_per_recovery_s', d_res)}; recovery success rate, C minus B: "
                          f"{cell('recovery_success_rate', d_succ)}. Cost is recovery time because no model is called (USD cost is 0).")
    out["H3"] = ("untested", "An LLM-judge-only verifier needs a language model. None is called in this build, so the comparison was not built or run, and nothing was simulated in its place.")
    if "D" in r.m["systems"]:
        f1, sf = r.diff("all", "C", "D", "field_f1"), r.diff("all", "C", "D", "silent_failure_rate")
        loss = shown_lower(f1) or shown_higher(sf)
        beats = shown_higher(f1) or shown_lower(sf)
        not_worse_pt = (f1["estimate"] or 0) >= 0 or (sf["estimate"] or 0) <= 0
        verdict = "not supported" if loss else ("supported" if not_worse_pt else "not supported")
        word = "a loss is shown" if loss else ("D beats C" if beats else "no loss is shown")
        lat = r.diff("all", "C", "D", "latency_per_doc_s")
        out["H4"] = (verdict, f"D minus C, all test documents: field F1 {cell('field_f1', f1)}; silent failure rate {cell('silent_failure_rate', sf)} ({word}). "
                              f"Latency per document {cell('latency_per_doc_s', lat)} (reported, does not decide H4).")
    else:
        out["H4"] = ("untested", "System D was not part of this run.")
    return out


def table(rows: list[list[str]], head: list[str]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(x) + " |" for x in rows]


def metric_table(r: Run, subset: str, systems: list[str], metrics: list[str]) -> list[str]:
    rows = [[LABELS[m]] + [cell(m, r.metric(subset, s, m)) for s in systems] for m in metrics]
    return table(rows, ["Metric"] + [NAMES[s] for s in systems])


HEADLINE = ["silent_failure_rate", "silent_among_accepted", "field_f1", "total_exact_match", "coverage", "accepted_accuracy", "detection_recall_doc", "false_alarm_final",
            "recovery_success_rate", "verified_recovery_precision", "recovery_s_per_doc", "resolved_per_recovery_s", "latency_per_doc_s"]


def build(full: Run, repeat: Run | None, ablation: Run | None) -> str:
    L: list[str] = []
    man = full.man
    ds = man["dataset"]
    v = verdicts(full)
    L += ["# VERIX results (P10)", "",
          f"**Synthetic data, image faults of category F1 only, rule-based extraction, no language model called.** {ds['n_cases']} test documents "
          f"({ds['n_clean']} clean, {ds['n_faulted']} faulted) from `{ds['name']}`. These results do not describe real invoices. Read the limitations before quoting any number.", "",
          "Every number below is read from a saved run in `eval/results/` by `eval/reports/results_md.py`; none is typed in. Intervals are 95% bootstrap intervals that resample "
          f"documents ({man['stats']['bootstrap_resamples']:,} resamples, seed {man['seeds']['bootstrap']}). Differences are second system minus first, on the same documents.", "",
          "## 1. Hypotheses", "", "Decision rules were written and committed before the test split was run (`docs/ASSUMPTIONS.md` A14).", ""]
    L += table([[h, {"H1": "MUST", "H2": "MUST", "H3": "SHOULD", "H4": "COULD"}[h], f"**{v[h][0]}**", v[h][1]] for h in ("H1", "H2", "H3", "H4")], ["Hypothesis", "Priority", "Verdict", "Evidence"])
    L += ["", "- **H1** VERIX lowers the silent failure rate against a baseline and a blind-retry agent.",
          "- **H2** Targeted recovery resolves more failures per unit cost than blind retry.",
          "- **H3** Independent verifiers give fewer false \"verified\" outcomes than an LLM-judge-only verifier.",
          "- **H4** A learned diagnosis and policy matches or beats the rules on held-out documents.", ""]

    systems = full.m["systems"]
    L += ["## 2. Main results (test split)", "", f"Source: `eval/results/{full.name}` (`metrics.json`, subsets `all`, `clean`, `faulted`).", ""]
    for sub, title in (("all", "All documents"), ("faulted", "Faulted documents"), ("clean", "Clean documents")):
        L += [f"### {title} ({full.m['subsets'][sub]['n_cases']})", ""] + metric_table(full, sub, systems, HEADLINE) + [""]
    L += ["Counts behind the silent failure rate (all documents):", ""]
    L += table([[NAMES[s], str(full.count("all", s, "outputs")), str(full.count("all", s, "silent")), str(full.count("all", s, "accepted")), str(full.count("all", s, "job_errors"))]
                for s in systems], ["System", "Field outputs", "Wrong and accepted", "Accepted", "Jobs ended in a tool error"])
    L += ["", "Reading the table: A and B accept every output, so for them \"accepted\" means \"returned\". C and D accept only what passes the verification gate, and the gate is the only "
              "path to verified or recovered. Coverage is the price of that: the share of outputs C and D are willing to stand behind.", ""]

    L += ["## 3. Paired comparisons", "", "Intervals are paired bootstrap; p-values are exact McNemar (binary outcomes) or Wilcoxon signed-rank (per-document values), Holm-corrected within the subset.", ""]
    pairs = [("A", "C"), ("B", "C"), ("A", "B")] + ([("C", "D")] if "D" in systems else [])
    dm = ["silent_failure_rate", "field_f1", "coverage", "accepted_accuracy", "recovery_success_rate", "resolved_per_recovery_s", "recovery_s_per_doc", "latency_per_doc_s"]
    rows = []
    for a, b in pairs:
        for m in dm:
            d = full.diff("all", a, b, m)
            rows.append([f"{a} vs {b}", LABELS[m], cell(m, d) if d["estimate"] is not None else "n/a"])
    L += table(rows, ["Pair", "Difference in", "Estimate [95% interval]"]) + [""]
    rows = []
    for a, b in pairs:
        for name, t in full.tests("all", a, b).items():
            n = t.get("n", t.get("only_a", 0) + t.get("only_b", 0))
            rows.append([f"{a} vs {b}", name, str(int(n)), f"{t['p']:.4f}", f"{t['p_holm']:.4f}"])
    L += table(rows, ["Pair", "Test", "n changed", "p", "p (Holm)"]) + [""]

    L += ["## 4. Per fault type and severity", "",
          "Only category F1 (image degradation) is injected. The other categories in the PRD (F2 to F4) are not covered, so there is no breakdown for them; fields the page never "
          "prints (currency, discount) are the only F5 cases and appear in the clean-page rows.", ""]
    for prefix, label in (("fault:", "Fault"), ("severity:", "Severity")):
        names = sorted(k for k in full.m["subsets"] if k.startswith(prefix))
        for metric in ("silent_failure_rate", "field_f1"):
            rows = [[k[len(prefix):], str(full.m["subsets"][k]["n_cases"])] + [cell(metric, full.metric(k, s, metric)) for s in systems] for k in names]
            L += [f"**{label}: {LABELS[metric]}**", ""] + table(rows, [label, "n"] + [NAMES[s] for s in systems]) + [""]
    figs = full.dir / "figures"
    if figs.exists():
        L += ["## 5. Figures", ""]
        for f, cap in (("silent_failure.png", "Silent failure rate with 95% intervals"), ("risk_coverage.png", "Risk-coverage curve: silent failure among accepted outputs against coverage"),
                       ("by_fault.png", "Silent failure rate by fault type")):
            if (figs / f).exists():
                L += [f"![{cap}](../eval/results/{full.name}/figures/{f})", f"*{cap}.*", ""]

    if ablation is not None:
        asys = ablation.m["systems"]
        L += ["## 6. Ablations", "", f"Source: `eval/results/{ablation.name}`. Each variant changes one component of C or D and goes through the same gate. Defined before the run in A14.", "",
              "- **C-random**: rules diagnosis, then a random valid action (is targeting better than chance?).",
              "- **D-diag**: learned diagnosis with the rule policy (rules against trained diagnosis).",
              "- **D-pol**: rules diagnosis with the learned bandit policy.",
              "- The LLM-judge-only verifier ablation was **not run** (no language model; see H3).", ""]
        L += metric_table(ablation, "all", asys, HEADLINE) + [""]
        rows = []
        for a, b in (("C_random", "C"), ("C", "D_diag"), ("C", "D_pol"), ("D_diag", "D"), ("D_pol", "D"), ("C", "D")):
            if a in asys and b in asys:
                for m in ("silent_failure_rate", "field_f1", "recovery_success_rate", "resolved_per_recovery_s", "recovery_s_per_doc"):
                    d = ablation.diff("all", a, b, m)
                    rows.append([f"{a} vs {b}", LABELS[m], cell(m, d) if d["estimate"] is not None else "n/a"])
        L += ["Paired differences (second minus first):", ""] + table(rows, ["Pair", "Difference in", "Estimate [95% interval]"]) + [""]
        afigs = ablation.dir / "figures"
        if afigs.exists():
            L += [f"![Ablation silent failure rate](../eval/results/{ablation.name}/figures/silent_failure.png)", "*Silent failure rate, ablation run.*", ""]

    L += ["## 7. Reproducibility", ""]
    rows = [["Full run", f"`{full.name}`", f"`{full.man['outcome_sha256'][:16]}`", f"`{full.man['git']['commit'][:10]}`", str(full.man["git"]["dirty"])]]
    if repeat is not None:
        same = repeat.man["outcome_sha256"] == full.man["outcome_sha256"]
        rows.append(["Rerun from scratch", f"`{repeat.name}`", f"`{repeat.man['outcome_sha256'][:16]}`", f"`{repeat.man['git']['commit'][:10]}`", str(repeat.man["git"]["dirty"])])
        same_metrics = all(full.m["subsets"][s]["systems"][x][m]["estimate"] == repeat.m["subsets"][s]["systems"][x][m]["estimate"]
                           for s in ("all", "clean", "faulted") for x in systems for m in ("silent_failure_rate", "field_f1", "coverage", "recovery_success_rate"))
    if ablation is not None:
        rows.append(["Ablation run", f"`{ablation.name}`", f"`{ablation.man['outcome_sha256'][:16]}`", f"`{ablation.man['git']['commit'][:10]}`", str(ablation.man["git"]["dirty"])])
    L += table(rows, ["Run", "Directory", "Outcome hash", "Code commit", "Dirty tree"]) + [""]
    if repeat is not None:
        L += [f"The outcome hash covers every returned and accepted value of every field for every system; latency is excluded because it depends on the machine's load. "
              f"The rerun from scratch **{'produced the same outcome hash' if same else 'DID NOT produce the same outcome hash'}**, and the headline estimates "
              f"{'are identical' if same_metrics else 'DIFFER'}. Because outcomes are deterministic, a repeated run carries no new statistical information (`repetitions` is 1 in each manifest); the "
              "uncertainty shown comes from resampling documents.", ""]
    L += ["Release candidate: local git tag `rc1`. The tag could not be pushed from this environment, so the code is identified by the commit above. Configuration hash: "
          f"`{man['config']['sha256'][:16]}`; dataset hash: `{ds['dataset_hash'][:16]}`; learned models: " + ", ".join(f"{k} `{h[:12]}`" for k, h in (man.get('learned_models') or {}).items()) + ".", "",
          "To regenerate: `make eval-full`, `make eval-ablation`, `make figures`, then `python -m eval.reports.results_md --full <run> --repeat <run> --ablation <run>` from `apps/api` with `PYTHONPATH=../..`.", ""]
    L += LIMITATIONS
    return "\n".join(L) + "\n"


LIMITATIONS = [
    "## 8. Limitations", "",
    "1. **Synthetic data only.** Every document is rendered by a generator (`synth-v1`), with one invoice layout family and one font. Nothing here measures performance on real invoices or receipts, and the faults are applied to clean pages, so a model that learns the generator's habits would look better than it is.",
    "2. **One fault category.** Only F1 (image degradation: blur, motion blur, noise, JPEG, downscale, low contrast, occlusion, rotation, three severities each) is injected. F2 to F4 (layout, structural and semantic faults) are untested, and per-category breakdowns for them do not exist. F5 (field not on the page) arises only from fields the generator never prints.",
    "3. **Deterministic, rule-based extraction.** OCR is Tesseract and extraction is rules. No language or vision model is called, the vision recovery action (R3) is off, and cost in dollars is 0 for every system. Hence H3 (an LLM-judge-only verifier) is untested, and H2 uses recovery time as its cost.",
    "4. **Only two recovery actions exist for images (R1, R2).** Blind retry therefore differs from targeted recovery only in ordering and in stopping, and System B is close to System A because a retry of the same deterministic reading often returns the same value. The rest of the recovery menu (R3 to R6) is not exercised here.",
    "5. **Untuned thresholds.** The detector, validator and gate thresholds in `configs/default.yaml` are placeholders. They were not tuned on the dev split for this run apart from the rule fixes recorded in A12, so the coverage and false-alarm numbers describe those placeholders, not an optimum.",
    "6. **Known leaks of the gate remain.** `Iyer` read as `lyer` passes because the two letters are the same glyph in the font; rotated line-item tables are parsed into shifted columns and phantom rows, and a quantity without row arithmetic can be verified (A12). Silent failures are not zero for C and D.",
    "7. **Detection recall at slot level is low by construction** because most failing slots are line-item cells of rows the extractor never produced, and nothing flags a row that was never read. The document-level recall is the fairer figure; both are reported.",
    "8. **Latency is noisy.** It is wall-clock time with several documents processed in parallel on shared CPUs. Compare orders of magnitude only. It is excluded from the outcome hash.",
    "9. **Recovery success definition changed once.** It originally counted fields that were already correct and merely flagged, which flattered blind retry. It now counts only fields whose first reading was wrong or missing and for which a retry ran. The change was made on dev before the test run (A14), and dev pilots saved before it use the old definition.",
    "10. **Statistics.** The bootstrap resamples documents and treats them as independent. Documents derived from the same generator seed family are not strictly independent, and the 95% intervals do not cover dataset-construction uncertainty. Repetitions add nothing here because outcomes are deterministic.",
    "11. **Figures and report code.** `eval/runners/figures.py` and `eval/reports/results_md.py` only format saved numbers; they were extended after the frozen commit and cannot change an outcome.", "",
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", required=True)
    ap.add_argument("--repeat", default=None)
    ap.add_argument("--ablation", default=None)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    full = Run(a.full)
    if full.man["kind"] != "full" or full.man["dataset"]["split"] != "test":
        raise SystemExit("RESULTS.md reports only a full run on the test split.")
    text = build(full, Run(a.repeat) if a.repeat else None, Run(a.ablation) if a.ablation else None)
    Path(a.out).write_text(text)
    print(f"Wrote {a.out}")


if __name__ == "__main__":
    main()
