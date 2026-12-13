"""Ablation variants (P10): each changes exactly one component of C or D; the gate stays in charge of every variant."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from eval.metrics.definitions import BASELINES, is_gate_system
from eval.runners.engine import ALL_SYSTEMS, VARIANTS, RandomPolicy, run_system
from eval.runners.harness import ALLOWED_SPLIT

from app.healing.policy import RulePolicy


def ctx(category: str, available: tuple[str, ...], failed: tuple[str, ...] = ()) -> SimpleNamespace:
    return SimpleNamespace(category=category, available=available, failed_actions=failed)


def test_only_a_and_b_are_ungated_so_every_variant_goes_through_the_gate() -> None:
    assert BASELINES == ("A", "B")
    assert not is_gate_system("A") and not is_gate_system("B")
    assert all(is_gate_system(s) for s in ("C", "D", *VARIANTS))
    assert set(ALL_SYSTEMS) == {"A", "B", "C", "D", *VARIANTS}


def test_random_policy_picks_only_valid_actions_and_is_reproducible() -> None:
    category = next(c for c, actions in RulePolicy.ORDER.items() if len(actions) >= 2)
    actions = RulePolicy.ORDER[category]
    c = ctx(category, actions)
    first = [RandomPolicy(7).select(c).action_id for _ in range(1)]  # type: ignore[union-attr]
    again = [RandomPolicy(7).select(c).action_id for _ in range(1)]  # type: ignore[union-attr]
    assert first == again
    seen = {RandomPolicy(seed).select(c).action_id for seed in range(40)}  # type: ignore[union-attr]
    assert seen <= set(actions) and len(seen) >= 2
    failed = ctx(category, actions, failed=(actions[0],))
    assert all(RandomPolicy(s).select(failed).action_id != actions[0] for s in range(20))  # type: ignore[union-attr]
    assert RandomPolicy(1).select(ctx(category, ())) is None
    assert RandomPolicy(1).select(ctx("no-such-category", actions)) is None


def test_the_ablation_run_is_test_split_only_like_the_full_run() -> None:
    assert ALLOWED_SPLIT["ablation"] == "test" == ALLOWED_SPLIT["full"]


def test_unknown_system_is_refused() -> None:
    with pytest.raises(ValueError):
        run_system(b"", "C_other", {})


def test_paired_differences_include_the_h2_and_coverage_metrics() -> None:
    from eval.metrics.analysis import DIFFERENCE_METRICS
    assert {"resolved_per_recovery_s", "recovery_success_rate", "recovery_s_per_doc", "coverage", "silent_failure_rate", "field_f1"} <= set(DIFFERENCE_METRICS)


def test_verdict_rules_follow_the_pre_registered_wording() -> None:
    from eval.reports.results_md import shown_higher, shown_lower
    assert shown_lower({"estimate": -0.02, "lo": -0.03, "hi": -0.01})
    assert not shown_lower({"estimate": -0.01, "lo": -0.03, "hi": 0.0})  # an interval touching zero is not shown
    assert shown_higher({"estimate": 0.02, "lo": 0.01, "hi": 0.03})
    assert not shown_higher({"estimate": None, "lo": None, "hi": None})
