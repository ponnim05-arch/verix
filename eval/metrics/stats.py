"""Statistics (TRD 15.3): seeded bootstrap over documents, exact McNemar, Wilcoxon signed-rank, Holm correction.

Implemented here rather than imported so the evaluation adds no dependency (CLAUDE.md rule 10); each is tested against a known value.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence

import numpy as np

from eval.metrics.definitions import COUNT_KEYS, value

Counts = Mapping[str, float]


def count_matrix(rows: Sequence[Counts]) -> np.ndarray:
    return np.array([[r.get(k, 0.0) for k in COUNT_KEYS] for r in rows], dtype=np.float64)


def _sums_dict(vec: np.ndarray) -> dict[str, float]:
    return {k: float(vec[i]) for i, k in enumerate(COUNT_KEYS)}


def bootstrap_indices(n: int, *, resamples: int, seed: int) -> np.ndarray:
    """Document indices for each resample. Reused across systems so differences are paired."""
    return np.random.default_rng(seed).integers(0, n, size=(resamples, n))


def resampled_sums(rows: Sequence[Counts], idx: np.ndarray, chunk: int = 500) -> np.ndarray:
    """Summed counts of every resample: shape (resamples, len(COUNT_KEYS)). Chunked to bound memory on large splits."""
    m = count_matrix(rows)
    return np.concatenate([m[idx[i:i + chunk]].sum(axis=1) for i in range(0, len(idx), chunk)])


def value_vec(metric: str, sums: np.ndarray) -> np.ndarray:
    """`definitions.value` over many resamples at once; NaN where the metric is undefined (zero denominator)."""
    from eval.metrics.definitions import RATIOS
    col = {k: sums[:, i] for i, k in enumerate(COUNT_KEYS)}
    if metric == "field_f1":
        num, den = 2 * col["tp"], 2 * col["tp"] + col["fp"] + col["fn"]
    elif metric == "field_recall":
        num, den = col["tp"], col["tp"] + col["fn"]
    elif metric == "verified_precision":
        num, den = col["verified_correct"], col["verified"]
    else:
        n_key, d_key = RATIOS[metric]
        num, den = col[n_key], col[d_key]
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(den > 0, num / np.where(den > 0, den, 1.0), np.nan)


def _interval(vals: np.ndarray, level: float) -> tuple[float | None, float | None]:
    vals = vals[~np.isnan(vals)]  # a resample in which the metric is undefined is skipped
    if vals.size == 0:
        return None, None
    a = (1 - level) / 2
    lo, hi = np.quantile(vals, [a, 1 - a])
    return float(lo), float(hi)


def bootstrap_metrics(rows: Sequence[Counts], metrics: Sequence[str], *, idx: np.ndarray | None = None, resamples: int = 10_000, seed: int = 0,
                      level: float = 0.95) -> dict[str, dict[str, float | None]]:
    """Point estimates and percentile intervals, resampling whole documents (fields of one document are not independent)."""
    n = len(rows)
    point = count_matrix(rows).sum(axis=0) if n else np.zeros(len(COUNT_KEYS))
    out: dict[str, dict[str, float | None]] = {}
    sums = None
    if n >= 2:
        idx = idx if idx is not None else bootstrap_indices(n, resamples=resamples, seed=seed)
        sums = resampled_sums(rows, idx)
    for metric in metrics:
        est = value(metric, _sums_dict(point)) if n else None
        lo, hi = (None, None) if (sums is None or est is None) else _interval(value_vec(metric, sums), level)
        out[metric] = {"estimate": est, "lo": lo, "hi": hi, "n": float(n)}
    return out


def bootstrap_metric(rows: Sequence[Counts], metric: str, **kw: object) -> dict[str, float | None]:
    return bootstrap_metrics(rows, [metric], **kw)[metric]  # type: ignore[arg-type]


def bootstrap_difference(a: Sequence[Counts], b: Sequence[Counts], metric: str, *, idx: np.ndarray | None = None, resamples: int = 10_000, seed: int = 0,
                         level: float = 0.95) -> dict[str, float | None]:
    """metric(b) - metric(a) over the same resampled documents (a and b are the same cases under two systems, in the same order)."""
    if len(a) != len(b):
        raise ValueError("Paired bootstrap needs the same cases for both systems.")
    n = len(a)
    va = value(metric, _sums_dict(count_matrix(a).sum(axis=0)))
    vb = value(metric, _sums_dict(count_matrix(b).sum(axis=0)))
    est = None if va is None or vb is None else vb - va
    if n < 2 or est is None:
        return {"estimate": est, "lo": None, "hi": None}
    idx = idx if idx is not None else bootstrap_indices(n, resamples=resamples, seed=seed)
    lo, hi = _interval(value_vec(metric, resampled_sums(b, idx)) - value_vec(metric, resampled_sums(a, idx)), level)
    return {"estimate": est, "lo": lo, "hi": hi}


def mcnemar_exact(a: Sequence[bool], b: Sequence[bool]) -> dict[str, float]:
    """Exact two-sided McNemar test on paired binary outcomes. `only_a` / `only_b` count the pairs where just that system had the outcome."""
    if len(a) != len(b):
        raise ValueError("Paired test needs the same cases for both systems.")
    only_a = sum(1 for x, y in zip(a, b, strict=True) if x and not y)
    only_b = sum(1 for x, y in zip(a, b, strict=True) if y and not x)
    n = only_a + only_b
    if n == 0:
        return {"only_a": 0.0, "only_b": 0.0, "p": 1.0}
    k = min(only_a, only_b)
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2**n)
    return {"only_a": float(only_a), "only_b": float(only_b), "p": p}


def wilcoxon_signed_rank(diffs: Sequence[float]) -> dict[str, float]:
    """Two-sided Wilcoxon signed-rank test on paired differences (zeros dropped). Exact distribution (given the observed ties) up to
    50 non-zero pairs, normal approximation with tie and continuity correction beyond."""
    d = [x for x in diffs if x != 0]
    n = len(d)
    if n == 0:
        return {"n": 0.0, "statistic": 0.0, "p": 1.0}
    order = sorted(range(n), key=lambda i: abs(d[i]))
    ranks = [0.0] * n
    i = 0
    tie_term = 0.0
    while i < n:
        j = i
        while j + 1 < n and abs(d[order[j + 1]]) == abs(d[order[i]]):
            j += 1
        r = (i + j) / 2 + 1
        for t in range(i, j + 1):
            ranks[order[t]] = r
        size = j - i + 1
        tie_term += size**3 - size
        i = j + 1
    w_plus = sum(r for r, x in zip(ranks, d, strict=True) if x > 0)
    w_minus = sum(r for r, x in zip(ranks, d, strict=True) if x < 0)
    stat = min(w_plus, w_minus)
    if n <= 50:
        twice = [int(round(2 * r)) for r in ranks]  # integer ranks so the exact distribution can be built by counting subsets
        total = sum(twice)
        ways = [0] * (total + 1)
        ways[0] = 1
        for r in twice:
            for s in range(total, r - 1, -1):
                ways[s] += ways[s - r]
        cut = int(round(2 * stat))
        tail = sum(ways[: cut + 1])
        p = min(1.0, 2 * tail / 2**n)
    else:
        mean = n * (n + 1) / 4
        var = n * (n + 1) * (2 * n + 1) / 24 - tie_term / 48
        z = (abs(stat - mean) - 0.5) / math.sqrt(var) if var > 0 else 0.0
        p = min(1.0, math.erfc(max(z, 0.0) / math.sqrt(2)))
    return {"n": float(n), "statistic": float(stat), "p": p}


def holm(pvalues: Mapping[str, float]) -> dict[str, float]:
    """Holm-Bonferroni adjusted p-values for a family of comparisons."""
    items = sorted(pvalues.items(), key=lambda kv: kv[1])
    m = len(items)
    out: dict[str, float] = {}
    running = 0.0
    for i, (k, p) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        out[k] = running
    return out


def per_case_values(rows: Sequence[Counts], fn: Callable[[Counts], float | None]) -> list[float | None]:
    return [fn(r) for r in rows]
