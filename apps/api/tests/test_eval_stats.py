"""Statistics against known values, and the bootstrap's behaviour."""
from __future__ import annotations

import pytest
from eval.metrics.definitions import COUNT_KEYS
from eval.metrics.stats import bootstrap_difference, bootstrap_metric, holm, mcnemar_exact, wilcoxon_signed_rank


def row(**kw: float) -> dict[str, float]:
    r = dict.fromkeys(COUNT_KEYS, 0.0)
    r.update(kw)
    return r


def test_wilcoxon_matches_the_published_example() -> None:
    d = [6, 8, 14, 16, 23, 24, 28, 29, 41, -48, 49, 56, 60, -67, 75]  # SciPy documentation example
    r = wilcoxon_signed_rank(d)
    assert r["statistic"] == 24.0 and r["p"] == pytest.approx(0.041259765625)


def test_wilcoxon_drops_zero_differences_and_handles_no_signal() -> None:
    assert wilcoxon_signed_rank([0, 0, 0])["p"] == 1.0
    assert wilcoxon_signed_rank([1, 1, 1, 1, 1, 1])["p"] == pytest.approx(2 / 64)  # all positive, tied: exact two-sided p of 6 pairs


def test_wilcoxon_normal_approximation_agrees_with_exact_near_the_boundary() -> None:
    d = [(-1) ** i * (i + 1) * 0.1 for i in range(60)]  # 60 pairs uses the approximation; a balanced sign pattern is not significant
    assert wilcoxon_signed_rank(d)["p"] > 0.5


def test_mcnemar_exact_matches_the_binomial() -> None:
    a = [True] * 2 + [False] * 9 + [True] * 5
    b = [False] * 2 + [True] * 9 + [True] * 5
    r = mcnemar_exact(a, b)
    assert (r["only_a"], r["only_b"]) == (2.0, 9.0) and r["p"] == pytest.approx(0.0654296875)  # 2 * P(X <= 2), X ~ Bin(11, 0.5)
    assert mcnemar_exact([True, False], [True, False])["p"] == 1.0  # no discordant pairs


def test_holm_is_monotone_and_capped() -> None:
    adj = holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adj == {"a": pytest.approx(0.03), "c": pytest.approx(0.06), "b": pytest.approx(0.06)}
    assert holm({"x": 0.9, "y": 0.8})["x"] == 1.0


def test_bootstrap_is_seeded_and_brackets_the_estimate() -> None:
    rows = [row(outputs=10 + i % 7, silent=float(i % 5 == 0), accepted=10, cases=1) for i in range(40)]
    a = bootstrap_metric(rows, "silent_failure_rate", resamples=2000, seed=3)
    b = bootstrap_metric(rows, "silent_failure_rate", resamples=2000, seed=3)
    assert a == b
    assert a["estimate"] == pytest.approx(8 / sum(10 + i % 7 for i in range(40))) and a["lo"] <= a["estimate"] <= a["hi"]  # type: ignore[operator]
    assert bootstrap_metric(rows, "silent_failure_rate", resamples=2000, seed=4) != a  # a different seed gives different resamples


def test_bootstrap_of_an_undefined_metric_is_undefined_not_zero() -> None:
    r = bootstrap_metric([row(cases=1), row(cases=1)], "detection_recall", resamples=100, seed=1)
    assert r["estimate"] is None and r["lo"] is None


def test_paired_difference_uses_the_same_documents() -> None:
    a = [row(outputs=10, silent=1.0, accepted=10, cases=1) for _ in range(30)]
    b = [row(outputs=10, silent=0.0, accepted=10, cases=1) for _ in range(30)]
    d = bootstrap_difference(a, b, "silent_failure_rate", resamples=500, seed=1)
    assert d["estimate"] == pytest.approx(-0.1) and d["lo"] == pytest.approx(-0.1) and d["hi"] == pytest.approx(-0.1)  # identical pairs: no spread
    with pytest.raises(ValueError):
        bootstrap_difference(a, b[:-1], "silent_failure_rate")
