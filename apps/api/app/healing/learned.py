"""Learned components for System D (TRD 8.3, 11.4; FR-DIAG-2, FR-REC-4). Both are optional and trained offline on the `train` split.

Neither component sees or sets a value. The diagnoser returns a failure category; the policy returns an action. The verification gate decides
every value exactly as it does for System C, so a wrong learned choice can waste a retry but cannot make a wrong value verified.

Inference needs only NumPy. Models are saved as JSON (no pickle) so they can be read, hashed and reviewed.
"""
from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from app.healing.detector import DetectorConfig, Diagnosis
from app.healing.features import Signals
from app.healing.policy import ActionChoice, PolicyContext, RulePolicy

STOP = "STOP"  # the policy may decline to retry: reward 0, no latency spent
CATEGORIES = ("F1", "F2", "F3", "F4", "F5", "NONE")
VALIDATORS = ("schema", "arithmetic", "grounding", "legibility", "crossengine")
# Signals the classifier may read (TRD 11.1). The field's name is deliberately absent: it would let the model learn quirks of one generator.
NUMERIC = ("blur_score", "skew_abs", "contrast", "noise", "ocr_conf", "ocr_min_conf", "low_conf_fraction", "crossengine_agreement", "text_height_px",
           "chars_per_page", "garbage_ratio", "grounding_score", "attempt_index")
FLAGS = ("text_layer", "missing_required", "tool_error", *(f"fail_{v}" for v in VALIDATORS))
FEATURES = (*NUMERIC, *FLAGS)


def featurize(flat: Mapping[str, Any]) -> list[float]:
    """One row of features from `Signals.flat()`. A signal that does not exist for this field is NaN (the model imputes it)."""
    nan = float("nan")
    failed = set(str(flat.get("failed_validators") or "").split(","))
    row: list[float] = []
    for k in NUMERIC:
        if k == "skew_abs":
            v = flat.get("skew_deg")
            row.append(abs(float(v)) if v is not None else nan)
        else:
            v = flat.get(k)
            row.append(float(v) if v is not None else nan)
    for k in FLAGS:
        if k.startswith("fail_"):
            row.append(1.0 if k[5:] in failed else 0.0)
        else:
            v = flat.get(k)
            row.append(1.0 if v else 0.0)
    return row


# ---- diagnosis: a forest of trees exported from scikit-learn --------------------------------------------------------------------
@dataclass(frozen=True)
class ForestModel:
    classes: tuple[str, ...]
    impute: tuple[float, ...]            # per feature: the training median, used when a signal is missing
    trees: tuple[dict[str, list[Any]], ...]  # children_left, children_right, feature, threshold, value (class fractions per node)
    meta: dict[str, Any] = field(default_factory=dict)

    def proba(self, row: Sequence[float]) -> dict[str, float]:
        x = [self.impute[i] if math.isnan(v) else v for i, v in enumerate(row)]
        total = np.zeros(len(self.classes))
        for t in self.trees:
            n = 0
            while t["left"][n] != -1:
                n = t["left"][n] if x[t["feature"][n]] <= t["threshold"][n] else t["right"][n]
            total += np.asarray(t["value"][n])
        total /= len(self.trees)
        return {c: float(p) for c, p in zip(self.classes, total, strict=True)}

    def to_json(self) -> dict[str, Any]:
        return {"kind": "forest", "features": list(FEATURES), "classes": list(self.classes), "impute": list(self.impute), "trees": list(self.trees), "meta": self.meta}

    @classmethod
    def from_json(cls, d: Mapping[str, Any]) -> ForestModel:
        if tuple(d["features"]) != FEATURES:
            raise ValueError("This model was trained on a different feature list; retrain it.")
        return cls(tuple(d["classes"]), tuple(d["impute"]), tuple(d["trees"]), dict(d.get("meta", {})))


class LearnedDiagnoser:
    """A trained classifier in place of the rules detector. Below `min_confidence` it explains nothing (NONE), like the rules do."""
    name = "classifier"

    def __init__(self, model: ForestModel, min_confidence: float) -> None:
        self.model, self.min_confidence = model, min_confidence

    def __call__(self, s: Signals, cfg: DetectorConfig | None = None) -> Diagnosis:
        p = self.model.proba(featurize(s.flat()))
        top = max(p, key=lambda c: p[c])
        if p[top] < self.min_confidence:
            return Diagnosis("NONE", self.name, (f"The classifier was not confident enough to name a cause (best guess {top}, {p[top]:.0%}).",))
        if top == "NONE":
            return Diagnosis("NONE", self.name, (f"The classifier found no cause that recovery could act on ({p[top]:.0%}).",))
        return Diagnosis(top, self.name, (f"The classifier judged this a {top} failure ({p[top]:.0%} sure).",))  # type: ignore[arg-type]


# ---- policy: LinUCB with action masking -----------------------------------------------------------------------------------------
CTX_FEATURES = ("bias", *(f"cat_{c}" for c in CATEGORIES), "blur_score", "skew_abs", "contrast", "noise", "ocr_conf", "text_layer", "attempt_index")


def context_vector(ctx: PolicyContext, scale: Mapping[str, tuple[float, float]]) -> np.ndarray:
    """Category, blur, skew, OCR confidence, text-layer flag and attempt index (TRD 11.4), standardised with the training mean and spread."""
    f = ctx.signals
    raw: dict[str, float] = {"bias": 1.0, **{f"cat_{c}": 1.0 if ctx.category == c else 0.0 for c in CATEGORIES}}
    for k, src in (("blur_score", "blur_score"), ("contrast", "contrast"), ("noise", "noise"), ("ocr_conf", "ocr_conf")):
        v = f.get(src)
        raw[k] = float(v) if v is not None else float("nan")
    sk = f.get("skew_deg")
    raw["skew_abs"] = abs(float(sk)) if sk is not None else float("nan")
    raw["text_layer"] = 1.0 if f.get("text_layer") else 0.0
    raw["attempt_index"] = float(ctx.attempt_index)
    out = []
    for k in CTX_FEATURES:
        v = raw[k]
        if math.isnan(v):
            v = 0.0  # a missing signal sits at the training mean (0 after standardising)
        elif k in scale:
            mean, sd = scale[k]
            v = (v - mean) / (sd or 1.0)
        out.append(v)
    return np.asarray(out)


class LinUCB:
    """One ridge regression per arm; the score is the predicted reward plus `alpha` times its uncertainty."""

    def __init__(self, arms: Sequence[str], dim: int, *, alpha: float, ridge: float) -> None:
        self.arms, self.dim, self.alpha, self.ridge = tuple(arms), dim, alpha, ridge
        self.A = {a: ridge * np.eye(dim) for a in arms}
        self.b = {a: np.zeros(dim) for a in arms}

    def score(self, arm: str, x: np.ndarray) -> float:
        inv = np.linalg.inv(self.A[arm])
        theta = inv @ self.b[arm]
        return float(theta @ x + self.alpha * math.sqrt(max(float(x @ inv @ x), 0.0)))

    def update(self, arm: str, x: np.ndarray, reward: float) -> None:
        self.A[arm] = self.A[arm] + np.outer(x, x)
        self.b[arm] = self.b[arm] + reward * x

    def to_json(self) -> dict[str, Any]:
        return {"arms": list(self.arms), "dim": self.dim, "alpha": self.alpha, "ridge": self.ridge,
                "A": {a: m.tolist() for a, m in self.A.items()}, "b": {a: v.tolist() for a, v in self.b.items()}}

    @classmethod
    def from_json(cls, d: Mapping[str, Any]) -> LinUCB:
        m = cls(d["arms"], int(d["dim"]), alpha=float(d["alpha"]), ridge=float(d["ridge"]))
        m.A = {a: np.asarray(v) for a, v in d["A"].items()}
        m.b = {a: np.asarray(v) for a, v in d["b"].items()}
        return m


class BanditPolicy:
    """System D's policy (TRD 11.4). Valid actions come from the same category table as the rule policy (action masking); among them the bandit
    picks the highest score, or STOP when no action is expected to pay for itself. Every decision is kept for `recovery_attempts.policy_context`."""
    name = "bandit"

    def __init__(self, bandit: LinUCB, scale: Mapping[str, tuple[float, float]]) -> None:
        self.bandit, self.scale = bandit, dict(scale)
        self.decisions: dict[tuple[str, int | None], dict[str, Any]] = {}

    def valid_arms(self, ctx: PolicyContext) -> list[str]:
        order = RulePolicy.ORDER.get(ctx.category, ())
        return [a for a in order if a in ctx.available and a not in ctx.failed_actions and a in self.bandit.arms]

    def select(self, ctx: PolicyContext) -> ActionChoice | None:
        arms = self.valid_arms(ctx)
        if not arms:
            return None
        x = context_vector(ctx, self.scale)
        scores = {a: self.bandit.score(a, x) for a in (*arms, STOP)}
        best = max(scores, key=lambda a: scores[a])  # ties keep the rule order, STOP last
        self.decisions[(ctx.field_key, ctx.row_no)] = {"policy": "linucb", "chosen": best, "scores": {a: round(v, 4) for a, v in scores.items()}, "masked_to": arms}
        return None if best == STOP else ActionChoice(best)

    def update(self, ctx: PolicyContext, choice: ActionChoice, reward: float) -> None:
        return None  # trained offline; the product never learns from a document it is processing

    def to_json(self) -> dict[str, Any]:
        return {"kind": "linucb", "ctx_features": list(CTX_FEATURES), "scale": {k: list(v) for k, v in self.scale.items()}, "bandit": self.bandit.to_json()}

    @classmethod
    def from_json(cls, d: Mapping[str, Any]) -> BanditPolicy:
        if tuple(d["ctx_features"]) != CTX_FEATURES:
            raise ValueError("This policy was trained on a different context; retrain it.")
        return cls(LinUCB.from_json(d["bandit"]), {k: (float(v[0]), float(v[1])) for k, v in d["scale"].items()})


def learning_config() -> dict[str, Any]:
    from app.config import load_yaml_config
    return dict(load_yaml_config().get("learning", {}))


def model_dir() -> Path:
    from app.config import get_settings
    cfg = learning_config()
    return (get_settings().config_path.resolve().parent.parent / str(cfg.get("model_dir", "eval/models"))).resolve()


def load_learned() -> tuple[LearnedDiagnoser, BanditPolicy]:
    """Load the saved models named in the configuration. Refuses to run without them rather than falling back silently."""
    cfg = learning_config()
    d = model_dir()
    diag_path, pol_path = d / str(cfg["diagnosis_model"]), d / str(cfg["policy_model"])
    for p in (diag_path, pol_path):
        if not p.exists():
            raise FileNotFoundError(f"{p} not found. Run `make learn` to train the models on the train split.")
    diagnoser = LearnedDiagnoser(ForestModel.from_json(json.loads(diag_path.read_text())), float(cfg.get("min_confidence", 0.5)))
    return diagnoser, BanditPolicy.from_json(json.loads(pol_path.read_text()))
