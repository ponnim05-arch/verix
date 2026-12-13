"""Readable tables generated from `metrics.json`. Nothing here computes a metric: it only formats numbers that are already saved."""
from __future__ import annotations

from typing import Any

PERCENT = {"detection_recall_doc", "silent_failure_rate", "silent_among_accepted", "field_precision", "field_recall", "total_exact_match", "coverage", "accepted_accuracy", "detection_recall",
           "false_alarm_first_pass", "false_alarm_final", "diagnosis_accuracy", "recovery_success_rate", "verified_recovery_precision", "verified_precision"}
LABELS = {
    "field_f1": "Field F1", "field_precision": "Field precision", "field_recall": "Field recall", "total_exact_match": "Total exact match",
    "silent_failure_rate": "**Silent failure rate** (wrong accepted / all outputs)", "silent_among_accepted": "Silent errors among accepted outputs",
    "coverage": "Coverage (accepted / outputs)", "accepted_accuracy": "Accuracy of accepted outputs", "detection_recall_doc": "Detection recall (documents)", "detection_recall": "Detection recall (slots; dropped rows are invisible)",
    "false_alarm_first_pass": "False-alarm rate (first pass)", "false_alarm_final": "False-alarm rate (final)", "diagnosis_accuracy": "Diagnosis accuracy",
    "recovery_success_rate": "Recovery success rate", "verified_recovery_precision": "**Verified-recovery precision**", "verified_precision": "First-pass verified precision",
    "cost_per_doc_usd": "Cost per document (USD)", "latency_per_doc_s": "Latency per document (s)", "recovery_s_per_doc": "Time in recovery per document (s)",
    "resolved_per_recovery_s": "Failures resolved per recovery second",
}


def fmt(metric: str, x: float | None) -> str:
    if x is None:
        return "n/a"
    return f"{100 * x:.1f}%" if metric in PERCENT else (f"{x:.3f}" if metric in ("field_f1", "resolved_per_recovery_s") else f"{x:.2f}")


def cell(metric: str, d: dict[str, Any]) -> str:
    if d["estimate"] is None:
        return "n/a"
    if d["lo"] is None:
        return fmt(metric, d["estimate"])
    return f"{fmt(metric, d['estimate'])} [{fmt(metric, d['lo'])}, {fmt(metric, d['hi'])}]"


def render_tables(m: dict[str, Any], *, title: str) -> str:
    systems = m["systems"]
    out = [f"# {title}", "", f"{m['n_cases']} documents. Intervals are 95% bootstrap ({m['bootstrap']['resamples']:,} resamples of documents, seed {m['bootstrap']['seed']}). "
           "`n/a` means undefined (no cases for the denominator) or not applicable to that system.", ""]
    for name in ("all", "clean", "faulted"):
        if name not in m["subsets"]:
            continue
        sub = m["subsets"][name]
        out += [f"## {name} ({sub['n_cases']} documents)", "", "| Metric | " + " | ".join(systems) + " |", "|---|" + "---|" * len(systems)]
        for metric in LABELS:
            out.append(f"| {LABELS[metric]} | " + " | ".join(cell(metric, sub["systems"][s][metric]) for s in systems) + " |")
        counts = " | ".join(f"{int(sub['systems'][s]['counts']['outputs'])} / {int(sub['systems'][s]['counts']['silent'])}" for s in systems)
        errs = " | ".join(str(int(sub["systems"][s]["counts"]["job_errors"])) for s in systems)
        out += [f"| Outputs / silent failures (counts) | {counts} |", f"| Jobs that ended in an error (tool failure) | {errs} |", ""]
    for prefix, label in (("fault:", "By fault type"), ("severity:", "By severity")):
        names = [k for k in m["subsets"] if k.startswith(prefix)]
        if not names:
            continue
        out += [f"## {label}", "", "| Subset | n | " + " | ".join(f"{s} silent failure" for s in systems) + " | " + " | ".join(f"{s} field F1" for s in systems) + " |",
                "|---|---|" + "---|" * (2 * len(systems))]
        for k in sorted(names):
            sub = m["subsets"][k]
            out.append(f"| {k[len(prefix):]} | {sub['n_cases']} | " + " | ".join(cell("silent_failure_rate", sub["systems"][s]["silent_failure_rate"]) for s in systems)
                       + " | " + " | ".join(cell("field_f1", sub["systems"][s]["field_f1"]) for s in systems) + " |")
        out.append("")
    for name, rows in m["comparisons"].items():
        out += [f"## Paired comparisons on `{name}`", "", "Differences are second minus first, with 95% paired-bootstrap intervals. p-values are exact McNemar (binary outcomes) or "
                "Wilcoxon signed-rank (per-document values); `p (Holm)` corrects for every test in this table.", "",
                "| Pair | Test | n changed | p | p (Holm) |", "|---|---|---|---|---|"]
        for r in rows:
            for tname, t in r["tests"].items():
                n = t.get("n", t.get("only_a", 0) + t.get("only_b", 0))
                out.append(f"| {r['pair']} | {tname} | {int(n)} | {t['p']:.4f} | {t['p_holm']:.4f} |")
        out += ["", "| Pair | Difference in | Estimate [95% interval] |", "|---|---|---|"]
        for r in rows:
            for metric, d in r["differences"].items():
                out.append(f"| {r['pair']} | {LABELS.get(metric, metric)} | {cell(metric, d) if d['estimate'] is not None else 'n/a'} |")
        out.append("")
    return "\n".join(out) + "\n"
