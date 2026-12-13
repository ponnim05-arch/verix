"""The metrics of PRD 11.2, defined once and only here. Every metric is a ratio of two sums of per-case counts, so the same
definition serves the point estimate, the bootstrap over documents and the per-fault breakdowns.

Terms (per output *slot*: a header field such as `total`, or a line-item cell such as `li2.amount`):
  truth     the canonical value the page prints, or None when the page does not print the field
  output    the value the system presents for the slot (None = nothing presented)
  correct   output is not None and equals truth        wrong    output is not None and differs from truth (or truth is None)
  accepted  the system lets the value through without a person: every output for A and B (validators log only), and only
            `verified` / `recovered` fields for C and D
  silent    accepted and wrong
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

COUNT_KEYS = (
    "cases", "outputs", "tp", "fp", "fn", "accepted", "accepted_correct", "silent", "correct", "correct_not_accepted",
    "total_has", "total_match",
    "failures", "failures_flagged", "fail_docs", "fail_docs_flagged", "job_errors", "valid_first", "valid_first_flagged", "first_verified", "first_verified_wrong",
    "diag_total", "diag_correct", "diag_on_clean",
    "attempted", "attempted_success", "recovered", "recovered_correct", "verified", "verified_correct",
    "latency_s", "recovery_s", "cost_usd", "case_silent",
)

# name -> (numerator, denominator). F1 is the only metric that is not a plain ratio and is handled in `value`.
RATIOS: dict[str, tuple[str, str]] = {
    "silent_failure_rate": ("silent", "outputs"),               # PRD primary: wrong accepted outputs / all outputs
    "silent_among_accepted": ("silent", "accepted"),            # the same errors over accepted outputs only
    "field_precision": ("tp", "outputs"),
    "total_exact_match": ("total_match", "total_has"),
    "detection_recall": ("failures_flagged", "failures"),       # slot level: failing slots flagged / failing slots (faulted cases)
    "detection_recall_doc": ("fail_docs_flagged", "fail_docs"),  # document level: faulted documents with an error that raised a flag / faulted documents with an error
    "false_alarm_first_pass": ("valid_first_flagged", "valid_first"),
    "false_alarm_final": ("correct_not_accepted", "correct"),
    "diagnosis_accuracy": ("diag_correct", "diag_total"),
    "recovery_success_rate": ("attempted_success", "attempted"),
    "verified_recovery_precision": ("recovered_correct", "recovered"),
    "first_pass_verified_precision": ("first_verified", "first_verified"),  # replaced below; see `value`
    "coverage": ("accepted", "outputs"),
    "accepted_accuracy": ("accepted_correct", "accepted"),
    "cost_per_doc_usd": ("cost_usd", "cases"),
    "latency_per_doc_s": ("latency_s", "cases"),
    "recovery_s_per_doc": ("recovery_s", "cases"),
    "resolved_per_recovery_s": ("attempted_success", "recovery_s"),  # H2's "per unit cost": no model is called, so cost is the time spent recovering
}
RATIOS.pop("first_pass_verified_precision")
HIGHER_IS_BETTER = {"field_f1", "field_precision", "field_recall", "total_exact_match", "detection_recall", "detection_recall_doc", "diagnosis_accuracy", "recovery_success_rate",
                    "verified_recovery_precision", "coverage", "accepted_accuracy", "resolved_per_recovery_s"}


def _slot_flags(rec: Mapping[str, Any]) -> tuple[bool, bool]:
    out = rec["value"] is not None
    return out, out and rec["value"] == rec["truth"]


BASELINES = ("A", "B")  # the validators only log for these; every other system (C, D and the ablation variants) lets the gate decide


def is_gate_system(system: str) -> bool:
    return system not in BASELINES


def case_counts(records: Sequence[Mapping[str, Any]], *, system: str, fault: Mapping[str, Any] | None, latency_s: float, cost_usd: float,
                error: str | None = None, recovery_s: float = 0.0) -> dict[str, float]:
    """Per-case sums. `fault` is the injected-fault record (None for a clean case); only its category is used."""
    c = dict.fromkeys(COUNT_KEYS, 0.0)
    c["cases"], c["latency_s"], c["cost_usd"], c["job_errors"] = 1.0, latency_s, cost_usd, float(error is not None)
    c["recovery_s"] = recovery_s
    gate_system = is_gate_system(system)
    for r in records:
        t, o = r["truth"], r["value"]
        output, correct = _slot_flags(r)
        wrong = output and not correct
        c["outputs"] += output
        c["tp"] += correct
        c["fp"] += wrong
        c["fn"] += t is not None and o != t
        if output and r["accepted"]:
            c["accepted"] += 1
            c["accepted_correct"] += correct
            c["silent"] += wrong
        c["correct"] += correct
        c["correct_not_accepted"] += correct and not r["accepted"]
        if r["slot"] == "total" and t is not None:
            c["total_has"] += 1
            c["total_match"] += correct
        # first pass, shared by all systems: what the validators did before any recovery
        fv = r["first_value"]
        first_correct = fv is not None and fv == t
        first_wrong = fv is not None and fv != t
        flagged = r["first_status"] in ("needs_review", "unresolved")
        if fault is not None and (first_wrong or (fv is None and t is not None)):
            c["failures"] += 1
            c["failures_flagged"] += flagged
            if gate_system and r["diagnoses"]:
                d = next((x for x in r["diagnoses"] if x["detector"] != "off"), None)
                if d is not None:
                    c["diag_total"] += 1
                    c["diag_correct"] += d["category"] == fault["category"]
        if fault is None and gate_system and r["diagnoses"]:
            c["diag_on_clean"] += 1
        if first_correct:
            c["valid_first"] += 1
            c["valid_first_flagged"] += flagged
        if r["first_status"] == "verified":
            c["first_verified"] += 1
            c["first_verified_wrong"] += first_wrong
        if r["attempts"] and t is not None and (first_wrong or fv is None):  # a recoverable failure: the first reading was wrong or missing, and recovery was tried
            c["attempted"] += 1
            c["attempted_success"] += correct and r["accepted"]
        if gate_system and r["status"] == "recovered":
            c["recovered"] += 1
            c["recovered_correct"] += correct
        if gate_system and r["status"] == "verified":
            c["verified"] += 1
            c["verified_correct"] += correct
    c["case_silent"] = float(c["silent"] > 0)
    if fault is not None and c["failures"] > 0:  # an effective fault: the first reading of this document had an error
        c["fail_docs"] = 1.0
        # detected = the first-pass gate flagged at least one of the slots whose first reading was wrong or missing (a flag elsewhere does not count)
        c["fail_docs_flagged"] = float(c["failures_flagged"] > 0)
    return c


def add_counts(rows: Iterable[Mapping[str, float]]) -> dict[str, float]:
    out = dict.fromkeys(COUNT_KEYS, 0.0)
    for row in rows:
        for k in COUNT_KEYS:
            out[k] += row.get(k, 0.0)
    return out


def value(name: str, s: Mapping[str, float]) -> float | None:
    """A metric from summed counts; None when its denominator is zero (the metric is undefined, never reported as 0)."""
    if name == "field_f1":
        den = 2 * s["tp"] + s["fp"] + s["fn"]
        return None if den == 0 else 2 * s["tp"] / den
    if name == "field_recall":
        den = s["tp"] + s["fn"]
        return None if den == 0 else s["tp"] / den
    if name == "verified_precision":
        return None if s["verified"] == 0 else s["verified_correct"] / s["verified"]
    num, den_key = RATIOS[name]
    return None if s[den_key] == 0 else s[num] / s[den_key]


ALL_METRICS = ("field_f1", "field_precision", "field_recall", "total_exact_match", "silent_failure_rate", "silent_among_accepted", "coverage",
               "accepted_accuracy", "detection_recall_doc", "detection_recall", "false_alarm_first_pass", "false_alarm_final", "diagnosis_accuracy", "recovery_success_rate",
               "verified_recovery_precision", "verified_precision", "cost_per_doc_usd", "latency_per_doc_s", "recovery_s_per_doc", "resolved_per_recovery_s")
# metrics that exist only for systems whose gate decides acceptance; for A and B they are reported as not applicable
GATE_ONLY = {"diagnosis_accuracy", "verified_recovery_precision", "verified_precision"}


def risk_coverage(records: Sequence[Mapping[str, Any]], *, gate_first: bool) -> list[tuple[float, float]]:
    """(coverage, accuracy) as outputs are auto-accepted from most to least trusted. Ranked by extraction confidence (missing = least
    trusted); with `gate_first` the gate's accepted outputs come first, so the curve starts at the gate's own operating point."""
    outs = [r for r in records if r["value"] is not None]
    if not outs:
        return []

    def key(r: Mapping[str, Any]) -> tuple[int, float]:
        conf = r["confidence"] if r["confidence"] is not None else -1.0
        return (0 if (gate_first and r["accepted"]) else 1, -conf)

    ranked = sorted(outs, key=key)
    pts, ok = [], 0
    for i, r in enumerate(ranked, 1):
        ok += r["value"] == r["truth"]
        pts.append((i / len(ranked), ok / i))
    return pts
