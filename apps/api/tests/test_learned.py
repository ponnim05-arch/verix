"""System D components: feature rows, the forest, the diagnoser's confidence floor, LinUCB, and the bandit policy's action masking."""
from __future__ import annotations

import math

import numpy as np
import pytest

from app.healing.detector import DetectorConfig
from app.healing.features import ImageSignals, OcrSignals, Signals
from app.healing.learned import (
    CATEGORIES,
    CTX_FEATURES,
    FEATURES,
    STOP,
    BanditPolicy,
    ForestModel,
    LearnedDiagnoser,
    LinUCB,
    context_vector,
    featurize,
)
from app.healing.policy import PolicyContext


def stump(feature: str, threshold: float, left: list[float], right: list[float]) -> dict[str, list]:  # type: ignore[type-arg]
    """A one-split tree: feature <= threshold goes left."""
    return {"left": [1, -1, -1], "right": [2, -1, -1], "feature": [FEATURES.index(feature), -2, -2], "threshold": [threshold, -2.0, -2.0],
            "value": [[0.0, 0.0], left, right]}


def forest() -> ForestModel:
    return ForestModel(("F1", "NONE"), tuple(1.0 for _ in FEATURES), (stump("blur_score", 0.25, [0.9, 0.1], [0.2, 0.8]),))


def signals(blur: float) -> Signals:
    return Signals(image=ImageSignals(blur, 0.0, 60.0, 1.0), ocr=OcrSignals(0.9, 0.8, 0.0, None, 20.0))


def test_features_follow_the_declared_list_and_missing_signals_are_nan() -> None:
    row = featurize(Signals(missing_required=True, failed_validators=("arithmetic",)).flat())
    assert len(row) == len(FEATURES)
    assert math.isnan(row[FEATURES.index("blur_score")])
    assert row[FEATURES.index("missing_required")] == 1.0 and row[FEATURES.index("fail_arithmetic")] == 1.0 and row[FEATURES.index("fail_schema")] == 0.0


def test_skew_is_used_without_its_sign() -> None:
    assert featurize({"skew_deg": -4.0})[FEATURES.index("skew_abs")] == 4.0


def test_forest_walks_trees_and_imputes_missing_values() -> None:
    m = forest()
    assert m.proba(featurize(signals(0.1).flat()))["F1"] == pytest.approx(0.9)
    assert m.proba(featurize(signals(0.9).flat()))["NONE"] == pytest.approx(0.8)
    assert m.proba(featurize(Signals().flat()))["NONE"] == pytest.approx(0.8)  # blur missing -> imputed as 1.0 -> the right branch


def test_forest_round_trips_through_json_and_rejects_another_feature_list() -> None:
    m = forest()
    again = ForestModel.from_json(m.to_json())
    assert again.proba(featurize(signals(0.1).flat())) == m.proba(featurize(signals(0.1).flat()))
    bad = {**m.to_json(), "features": ["other"]}
    with pytest.raises(ValueError, match="different feature list"):
        ForestModel.from_json(bad)


def test_diagnoser_names_no_cause_when_unsure_or_when_the_class_is_none() -> None:
    cfg = DetectorConfig()
    assert LearnedDiagnoser(forest(), 0.5)(signals(0.1), cfg).category == "F1"
    assert LearnedDiagnoser(forest(), 0.95)(signals(0.1), cfg).category == "NONE"  # 0.9 is below the floor
    assert LearnedDiagnoser(forest(), 0.5)(signals(0.9), cfg).category == "NONE"
    d = LearnedDiagnoser(forest(), 0.5)(signals(0.1), cfg)
    assert d.detector == "classifier" and d.explained


def test_linucb_learns_which_arm_pays_and_stop_scores_zero() -> None:
    b = LinUCB(("R1_preprocess_reocr", "R2_alt_ocr_engine", STOP), 2, alpha=0.0, ridge=1.0)
    x = np.array([1.0, 0.5])
    for _ in range(50):
        b.update("R1_preprocess_reocr", x, 1.0)
        b.update("R2_alt_ocr_engine", x, -1.0)
    assert b.score("R1_preprocess_reocr", x) > b.score(STOP, x) > b.score("R2_alt_ocr_engine", x)
    assert b.score(STOP, x) == 0.0


def ctx(category: str = "F1", failed: frozenset[str] = frozenset(), available: frozenset[str] | None = None) -> PolicyContext:
    return PolicyContext("total", None, category, {"blur_score": 0.1, "ocr_conf": 0.7}, failed, 0,
                         available if available is not None else frozenset({"R1_preprocess_reocr", "R2_alt_ocr_engine"}))


def trained(prefer: str) -> BanditPolicy:
    b = LinUCB(("R1_preprocess_reocr", "R2_alt_ocr_engine", STOP), len(CTX_FEATURES), alpha=0.0, ridge=1.0)
    x = context_vector(ctx(), {})
    for _ in range(30):
        b.update(prefer, x, 1.0)
    return BanditPolicy(b, {})


def test_policy_picks_the_learned_arm_and_logs_the_decision() -> None:
    p = trained("R2_alt_ocr_engine")
    choice = p.select(ctx())
    assert choice is not None and choice.action_id == "R2_alt_ocr_engine"
    log = p.decisions[("total", None)]
    assert log["chosen"] == "R2_alt_ocr_engine" and set(log["scores"]) == {"R1_preprocess_reocr", "R2_alt_ocr_engine", STOP}


def test_policy_masks_failed_unavailable_and_wrong_category_actions() -> None:
    p = trained("R2_alt_ocr_engine")
    after = p.select(ctx(failed=frozenset({"R2_alt_ocr_engine"})))
    assert after is None or after.action_id == "R1_preprocess_reocr"  # a failed action is never chosen again
    only = p.select(ctx(available=frozenset({"R1_preprocess_reocr"})))
    assert only is None or only.action_id == "R1_preprocess_reocr"
    assert p.select(ctx(category="F5")) is None and p.select(ctx(category="NONE")) is None  # no valid action: nothing to choose


def test_policy_declines_to_retry_when_no_action_is_expected_to_pay() -> None:
    b = LinUCB(("R1_preprocess_reocr", "R2_alt_ocr_engine", STOP), len(CTX_FEATURES), alpha=0.0, ridge=1.0)
    x = context_vector(ctx(), {})
    for a in ("R1_preprocess_reocr", "R2_alt_ocr_engine"):
        for _ in range(30):
            b.update(a, x, -0.5)
    assert BanditPolicy(b, {}).select(ctx()) is None


def test_policy_round_trips_through_json() -> None:
    p = trained("R1_preprocess_reocr")
    again = BanditPolicy.from_json(p.to_json())
    a, b = p.select(ctx()), again.select(ctx())
    assert a == b


def test_context_standardises_with_the_training_scale_and_puts_missing_signals_at_the_mean() -> None:
    scale = {"blur_score": (0.5, 0.25), "ocr_conf": (0.8, 0.1)}
    v = dict(zip(CTX_FEATURES, context_vector(ctx(), scale), strict=True))
    assert v["blur_score"] == pytest.approx(-1.6) and v["ocr_conf"] == pytest.approx(-1.0) and v["cat_F1"] == 1.0 and v["bias"] == 1.0
    v2 = dict(zip(CTX_FEATURES, context_vector(PolicyContext("t", None, "F1", {}, frozenset(), 0, frozenset()), scale), strict=True))
    assert v2["blur_score"] == 0.0
    assert set(CATEGORIES) >= {"F1", "NONE"}
