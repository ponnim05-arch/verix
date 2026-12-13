"""From per-case observations to the metric tables: subsets, bootstrap intervals, paired tests with Holm correction, risk-coverage curves."""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from eval.metrics.definitions import ALL_METRICS, GATE_ONLY, case_counts, is_gate_system, risk_coverage, value
from eval.metrics.stats import (
    bootstrap_difference,
    bootstrap_indices,
    bootstrap_metrics,
    holm,
    mcnemar_exact,
    wilcoxon_signed_rank,
)

PAIRS = (("A", "C"), ("B", "C"), ("A", "B"), ("C", "D"), ("C_random", "C"), ("D_diag", "D"), ("D_pol", "D"), ("C", "D_diag"), ("C", "D_pol"))  # (first, second): differences are second minus first


# Paired differences with intervals. The last four are what H2 (recovery per unit cost) and the coverage trade-off are decided on.
DIFFERENCE_METRICS = ("silent_failure_rate", "field_f1", "total_exact_match", "latency_per_doc_s", "coverage", "accepted_accuracy", "recovery_success_rate",
                      "resolved_per_recovery_s", "recovery_s_per_doc", "verified_recovery_precision")


def subsets(cases: Sequence[Mapping[str, Any]]) -> dict[str, list[int]]:
    out: dict[str, list[int]] = {"all": list(range(len(cases))), "clean": [], "faulted": []}
    for i, c in enumerate(cases):
        f = c["fault"]
        out["faulted" if f else "clean"].append(i)
        if f:
            out.setdefault(f"fault:{f['fault']}", []).append(i)
            out.setdefault(f"severity:{f['severity']}", []).append(i)
            out.setdefault(f"category:{f['category']}", []).append(i)
    return {k: v for k, v in out.items() if v}


def counts_by_system(cases: Sequence[Mapping[str, Any]], systems: Sequence[str]) -> dict[str, list[dict[str, float]]]:
    return {s: [case_counts(c["systems"][s]["records"], system=s, fault=c["fault"], latency_s=c["systems"][s]["latency_s"],
                            cost_usd=c["systems"][s]["cost_usd"], error=c["systems"][s]["error"], recovery_s=c["systems"][s].get("recovery_s", 0.0)) for c in cases] for s in systems}


def _case_f1(r: Mapping[str, float]) -> float | None:
    return value("field_f1", r)


def _case_silent_rate(r: Mapping[str, float]) -> float | None:
    return value("silent_failure_rate", r)


def _paired(fn: Callable[[Mapping[str, float]], float | None], a: Sequence[Mapping[str, float]], b: Sequence[Mapping[str, float]]) -> list[float]:
    out = []
    for x, y in zip(a, b, strict=True):
        fx, fy = fn(x), fn(y)
        if fx is not None and fy is not None:
            out.append(fy - fx)
    return out


def comparisons(cnt: Mapping[str, Sequence[Mapping[str, float]]], idx_rows: Sequence[int], *, resamples: int, seed: int, pairs: Sequence[tuple[str, str]]) -> list[dict[str, Any]]:
    """Paired comparisons on one subset. All tests of the subset form one family for the Holm correction."""
    rows: list[dict[str, Any]] = []
    pvals: dict[str, float] = {}
    sub = {s: [cnt[s][i] for i in idx_rows] for s in cnt}
    idx = bootstrap_indices(len(idx_rows), resamples=resamples, seed=seed) if len(idx_rows) > 1 else None
    for a, b in pairs:
        if a not in sub or b not in sub:
            continue
        sa, sb = sub[a], sub[b]
        row: dict[str, Any] = {"pair": f"{a} vs {b}", "first": a, "second": b, "n": len(idx_rows), "tests": {}, "differences": {}}
        for m in DIFFERENCE_METRICS:
            row["differences"][m] = bootstrap_difference(sa, sb, m, idx=idx, resamples=resamples, seed=seed)
        # binary outcomes: McNemar
        has_silent_a, has_silent_b = [bool(r["case_silent"]) for r in sa], [bool(r["case_silent"]) for r in sb]
        row["tests"]["case_has_silent_failure (McNemar)"] = mcnemar_exact(has_silent_a, has_silent_b)
        tm = [(x["total_match"] > 0, y["total_match"] > 0) for x, y in zip(sa, sb, strict=True) if x["total_has"] > 0 and y["total_has"] > 0]
        row["tests"]["total_exact_match (McNemar)"] = mcnemar_exact([p[0] for p in tm], [p[1] for p in tm])
        # continuous per-case values: Wilcoxon signed-rank
        row["tests"]["per_case_field_f1 (Wilcoxon)"] = wilcoxon_signed_rank(_paired(_case_f1, sa, sb))
        row["tests"]["per_case_silent_rate (Wilcoxon)"] = wilcoxon_signed_rank(_paired(_case_silent_rate, sa, sb))
        row["tests"]["per_case_latency_s (Wilcoxon)"] = wilcoxon_signed_rank([y["latency_s"] - x["latency_s"] for x, y in zip(sa, sb, strict=True)])
        for name, t in row["tests"].items():
            pvals[f"{a} vs {b} | {name}"] = t["p"]
        rows.append(row)
    adj = holm(pvals)
    for row in rows:
        for name, t in row["tests"].items():
            t["p_holm"] = adj[f"{row['first']} vs {row['second']} | {name}"]
    return rows


def downsample(points: list[tuple[float, float]], k: int = 150) -> list[list[float]]:
    if len(points) <= k:
        return [[round(x, 5), round(y, 5)] for x, y in points]
    step = len(points) / k
    return [[round(points[int(i * step)][0], 5), round(points[int(i * step)][1], 5)] for i in range(k)] + [[round(points[-1][0], 5), round(points[-1][1], 5)]]


def analyse(cases: Sequence[Mapping[str, Any]], systems: Sequence[str], *, resamples: int = 10_000, seed: int = 20260101) -> dict[str, Any]:
    cnt = counts_by_system(cases, systems)
    subs = subsets(cases)
    out: dict[str, Any] = {"systems": list(systems), "n_cases": len(cases), "bootstrap": {"resamples": resamples, "seed": seed, "unit": "document", "level": 0.95},
                           "subsets": {}, "comparisons": {}, "risk_coverage": {}}
    for name, ids in subs.items():
        idx = bootstrap_indices(len(ids), resamples=resamples, seed=seed) if len(ids) > 1 else None
        table: dict[str, Any] = {"n_cases": len(ids), "systems": {}}
        for s in systems:
            rows = [cnt[s][i] for i in ids]
            m: dict[str, Any] = dict(bootstrap_metrics(rows, [x for x in ALL_METRICS if is_gate_system(s) or x not in GATE_ONLY], idx=idx, resamples=resamples, seed=seed))
            for metric in ALL_METRICS:
                if metric in GATE_ONLY and not is_gate_system(s):
                    m[metric] = {"estimate": None, "lo": None, "hi": None, "n": float(len(rows)), "note": "not applicable: the validators only log for this system"}
            sums: dict[str, float] = {}
            for r in rows:
                for k, v in r.items():
                    sums[k] = sums.get(k, 0.0) + v
            m["counts"] = sums
            table["systems"][s] = m
        out["subsets"][name] = table
    for name in ("all", "faulted"):
        if name in subs:
            out["comparisons"][name] = comparisons(cnt, subs[name], resamples=resamples, seed=seed, pairs=tuple(p for p in PAIRS if all(x in systems for x in p)))
    for s in systems:
        recs = [r for c in cases for r in c["systems"][s]["records"]]
        out["risk_coverage"][s] = {"ranked_by": "extraction confidence", "points": downsample(risk_coverage(recs, gate_first=False))}
        if is_gate_system(s):
            out["risk_coverage"][s + "_gate_first"] = {"ranked_by": "gate verdict, then extraction confidence", "points": downsample(risk_coverage(recs, gate_first=True))}
    return out
