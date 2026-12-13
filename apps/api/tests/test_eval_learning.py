"""The training and checking code for System D: rewards, the dependent-field rule, metrics, offline replay, split guards."""
from __future__ import annotations

from typing import Any

import pytest
from eval.learning.episodes import log_episodes
from eval.learning.learn import LABELS, calibration, confusion, effective, offline_value, play, prf, reward

from app.healing.learned import STOP
from app.healing.policy import ActionChoice, PolicyContext

W = {"success": 1.0, "wrong_accepted": -2.0, "latency_per_s": 0.1, "cost_per_usd": 10.0}


def outcome(status: str, correct: bool, latency: float = 0.0, cost: float = 0.0) -> dict[str, Any]:
    return {"status": status, "correct": correct, "latency_s": latency, "cost_usd": cost}


def row(r1: dict[str, Any], r2: dict[str, Any], key: str = "total") -> dict[str, Any]:
    return {"doc": 0, "key": key, "signals": {}, "label": "F1", "rules": "F1", "outcomes": {"R1_preprocess_reocr": r1, "R2_alt_ocr_engine": r2}}


def test_reward_counts_success_wrong_acceptance_and_the_penalties() -> None:
    assert reward(outcome("recovered", True, 2.0), W) == pytest.approx(0.8)
    assert reward(outcome("recovered", False, 1.0), W) == pytest.approx(-2.1)  # a wrong value that passed the gate is the worst outcome
    assert reward(outcome("needs_review", False, 3.0, 0.01), W) == pytest.approx(-0.4)
    assert reward(outcome("unresolved", False), W) == 0.0


def test_dependent_field_rule_matches_the_loop() -> None:
    rows = [{"doc": 0, "signals": {}}, {"doc": 0, "signals": {"failed_validators": "arithmetic,crossengine"}}, {"doc": 1, "signals": {"failed_validators": "arithmetic"}}]
    assert effective(rows, ["F1", "NONE", "NONE"]) == ["F1", "F1", "NONE"]  # only beside an explained field of the same document


def test_macro_f1_confusion_and_missing_classes() -> None:
    y = ["F1", "F1", "F5", "NONE"]
    p = ["F1", "NONE", "F5", "NONE"]
    r = prf(y, p, LABELS)
    assert r["per_class"]["F1"]["precision"] == 1.0 and r["per_class"]["F1"]["recall"] == 0.5 and r["per_class"]["F5"]["f1"] == 1.0
    assert r["macro_f1"] == pytest.approx((2 / 3 + 1.0 + 2 / 3) / 3)
    assert confusion(y, p)["F1"] == {"F1": 1, "F5": 0, "NONE": 1}  # every class that appears is a column
    assert prf(["F1"], ["F1"], LABELS)["per_class"]["F5"]["f1"] is None  # an absent class has no score and is left out of the mean


class FixedPolicy:
    name = "fixed"

    def __init__(self, *actions: str) -> None:
        self.actions = list(actions)

    def select(self, ctx: PolicyContext) -> ActionChoice | None:
        nxt = [a for a in self.actions if a not in ctx.failed_actions]
        return ActionChoice(nxt[0]) if nxt else None

    def update(self, ctx: PolicyContext, choice: ActionChoice, reward: float) -> None:
        return None


def test_replay_stops_at_the_first_gate_accepted_value_and_respects_the_attempt_budget() -> None:
    r = row(outcome("needs_review", False, 1.0), outcome("recovered", True, 2.0))
    both = play(FixedPolicy("R1_preprocess_reocr", "R2_alt_ocr_engine"), r, "F1", W, max_attempts=2)
    assert both["attempts"] == 2 and both["correct"] == 1 and both["latency_s"] == 3.0 and both["reward"] == pytest.approx(-0.1 + 0.8)
    one = play(FixedPolicy("R1_preprocess_reocr", "R2_alt_ocr_engine"), r, "F1", W, max_attempts=1)
    assert one["attempts"] == 1 and one["correct"] == 0
    first_wins = play(FixedPolicy("R2_alt_ocr_engine", "R1_preprocess_reocr"), r, "F1", W, max_attempts=2)
    assert first_wins["attempts"] == 1  # done as soon as the gate accepts
    assert play(FixedPolicy(), r, "F1", W, max_attempts=2)["attempts"] == 0  # declining to retry costs nothing


def test_offline_value_counts_only_explained_fields() -> None:
    rows = [row(outcome("recovered", True), outcome("needs_review", False)), row(outcome("recovered", True), outcome("needs_review", False))]
    v = offline_value(lambda _i: FixedPolicy("R1_preprocess_reocr"), rows, ["F1", "F5"], W, 2)
    assert v["fields"] == 1 and v["correct"] == 1.0


def test_calibration_of_a_confident_and_a_hedging_model() -> None:
    from app.healing.learned import FEATURES, ForestModel, LearnedDiagnoser
    leaf = {"left": [-1], "right": [-1], "feature": [-2], "threshold": [-2.0], "value": [[0.9, 0.1]]}
    diag = LearnedDiagnoser(ForestModel(("F1", "NONE"), tuple(0.0 for _ in FEATURES), (leaf,)), 0.5)
    cal = calibration(diag, [{"signals": {}, "label": "F1"}] * 9 + [{"signals": {}, "label": "NONE"}])
    assert cal["ece"] == pytest.approx(0.0)  # 90% confident, right 9 times in 10


def test_episodes_refuse_the_test_split() -> None:
    with pytest.raises(ValueError, match="final reporting run"):
        log_episodes("test")


def test_stop_is_not_an_action_the_loop_could_run() -> None:
    from app.healing.actions import ACTIONS
    assert STOP not in ACTIONS
