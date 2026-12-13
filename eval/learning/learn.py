"""Train and check the learned components of System D (P9): a diagnosis classifier and a LinUCB recovery policy.

Reads recovery episodes logged by `eval.learning.episodes` (train split to fit, dev split to check; never test), writes the models to `eval/models/`
and a report to `eval/results/learn-<id>/` with everything needed to audit it. The comparison with the rules uses only the dev log. The real
test of System D is the end-to-end run through the evaluation harness, because this offline check cannot see how the gate treats a retry.

Reward of an action (TRD 11.4): success minus penalties, all weights from `configs/default.yaml` (`learning.bandit.reward`):
  +success          the action produced a value that passed the gate and equals the ground truth
  +wrong_accepted   (negative) it produced a value that passed the gate and is wrong: the worst outcome
  -latency_per_s    seconds the field spent in the action;  -cost_per_usd  model cost
STOP (decline to retry) always has reward 0.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from app.config import load_yaml_config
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
    model_dir,
)
from app.healing.policy import PolicyContext, RulePolicy
from eval.datasets.build import canonical_json, sha256
from eval.learning.episodes import ACTIONS
from eval.runners.harness import RESULTS_DIR, git_state

LABELS = ("F1", "F5", "NONE")  # the causes present in the synthetic logs (F2, F3 and F4 are not injected yet)
EXPLAINED = ("F1", "F2", "F3", "F4")


# ---- data ----------------------------------------------------------------------------------------------------------------------
def load_episodes(run_dir: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in (run_dir / "episodes.jsonl").read_text().splitlines() if line]


def latest_episodes(split: str) -> Path:
    runs = sorted(RESULTS_DIR.glob(f"episodes-{split}-*"))
    if not runs:
        raise FileNotFoundError(f"No episodes for the {split} split. Run `make episodes` first.")
    return runs[-1]


def flatten(eps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{"doc": i, "case_id": e["case_id"], **f} for i, e in enumerate(eps) for f in e["fields"]]


def effective(rows: list[dict[str, Any]], pred: list[str]) -> list[str]:
    """The loop's dependent-field rule, applied the same way to every diagnoser: a number that fails to add up beside an explained failure takes its category."""
    out = list(pred)
    by_doc: dict[int, list[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        by_doc[r["doc"]].append(i)
    for idx in by_doc.values():
        explained = next((out[i] for i in idx if out[i] in EXPLAINED), None)
        if explained:
            for i in idx:
                if out[i] == "NONE" and "arithmetic" in str(rows[i]["signals"].get("failed_validators") or ""):
                    out[i] = explained
    return out


# ---- diagnosis -----------------------------------------------------------------------------------------------------------------
def fit_forest(rows: list[dict[str, Any]], cfg: dict[str, Any]) -> ForestModel:
    from sklearn.ensemble import RandomForestClassifier
    X = np.array([featurize(r["signals"]) for r in rows], dtype=float)
    y = np.array([r["label"] for r in rows])
    med = np.array([float(np.median(col[~np.isnan(col)])) if (~np.isnan(col)).any() else 0.0 for col in X.T])  # a signal never seen in training is imputed as 0
    Xf = np.where(np.isnan(X), med, X)
    f = cfg["forest"]
    rf = RandomForestClassifier(n_estimators=int(f["n_estimators"]), max_depth=int(f["max_depth"]), min_samples_leaf=int(f["min_samples_leaf"]),
                                class_weight="balanced", random_state=int(f["seed"]), n_jobs=1).fit(Xf, y)
    trees = []
    for est in rf.estimators_:
        t = est.tree_
        val = t.value[:, 0, :]
        val = val / val.sum(axis=1, keepdims=True)
        trees.append({"left": t.children_left.tolist(), "right": t.children_right.tolist(), "feature": t.feature.tolist(), "threshold": t.threshold.tolist(), "value": val.tolist()})
    return ForestModel(tuple(str(c) for c in rf.classes_), tuple(float(m) for m in med), tuple(trees), {"n_train_fields": len(rows), "forest": dict(f)})


def oof_predictions(rows: list[dict[str, Any]], cfg: dict[str, Any], folds: int = 5) -> list[str]:
    """Out-of-fold predictions on the train split (folds by document), so the policy is trained on diagnoses made by a model that had not seen that document."""
    docs = sorted({r["doc"] for r in rows})
    rng = np.random.default_rng(int(cfg["bandit"]["seed"]))
    rng.shuffle(docs)
    fold_of = {d: i % folds for i, d in enumerate(docs)}
    out = [""] * len(rows)
    for k in range(folds):
        tr = [r for r in rows if fold_of[r["doc"]] != k]
        model = fit_forest(tr, cfg)
        diag = LearnedDiagnoser(model, float(cfg["min_confidence"]))
        for i, r in enumerate(rows):
            if fold_of[r["doc"]] == k:
                out[i] = _category(diag, r)
    return out


def _category(diag: LearnedDiagnoser, r: dict[str, Any]) -> str:
    p = diag.model.proba(featurize(r["signals"]))
    top = max(p, key=lambda c: p[c])
    return "NONE" if p[top] < diag.min_confidence else top


def prf(y: list[str], pred: list[str], labels: tuple[str, ...]) -> dict[str, Any]:
    per: dict[str, dict[str, float | None]] = {}
    for c in labels:
        tp = sum(1 for a, b in zip(y, pred, strict=True) if a == c and b == c)
        fp = sum(1 for a, b in zip(y, pred, strict=True) if a != c and b == c)
        fn = sum(1 for a, b in zip(y, pred, strict=True) if a == c and b != c)
        per[c] = {"precision": tp / (tp + fp) if tp + fp else None, "recall": tp / (tp + fn) if tp + fn else None, "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
                  "support": sum(1 for a in y if a == c)}
    present = [per[c]["f1"] for c in labels if per[c]["support"]]
    return {"per_class": per, "macro_f1": float(np.mean([f for f in present if f is not None])) if present else None,
            "accuracy": sum(1 for a, b in zip(y, pred, strict=True) if a == b) / len(y) if y else None}


def confusion(y: list[str], pred: list[str]) -> dict[str, dict[str, int]]:
    cols = [c for c in CATEGORIES if c in set(pred) | set(y)]
    return {t: {c: sum(1 for a, b in zip(y, pred, strict=True) if a == t and b == c) for c in cols} for t in sorted(set(y))}


def calibration(diag: LearnedDiagnoser, rows: list[dict[str, Any]], bins: int = 10) -> dict[str, Any]:
    conf, ok = [], []
    for r in rows:
        p = diag.model.proba(featurize(r["signals"]))
        top = max(p, key=lambda c: p[c])
        conf.append(p[top])
        ok.append(top == r["label"])
    conf_a, ok_a = np.array(conf), np.array(ok, dtype=float)
    table, ece = [], 0.0
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        m = (conf_a >= lo) & ((conf_a < hi) if b < bins - 1 else (conf_a <= hi))
        if m.any():
            table.append({"bin": f"{lo:.1f}-{hi:.1f}", "n": int(m.sum()), "mean_confidence": float(conf_a[m].mean()), "accuracy": float(ok_a[m].mean())})
            ece += m.mean() * abs(conf_a[m].mean() - ok_a[m].mean())
    return {"ece": float(ece), "bins": table}


def boot_macro_f1_diff(rows: list[dict[str, Any]], a: list[str], b: list[str], resamples: int, seed: int) -> list[float]:
    """95% interval of (macro-F1 of a) minus (macro-F1 of b), resampling documents."""
    docs = sorted({r["doc"] for r in rows})
    idx_by_doc = {d: [i for i, r in enumerate(rows) if r["doc"] == d] for d in docs}
    rng = np.random.default_rng(seed)
    diffs = []
    y = [r["label"] for r in rows]
    for _ in range(resamples):
        pick = rng.choice(len(docs), size=len(docs), replace=True)
        ii = [i for k in pick for i in idx_by_doc[docs[k]]]
        ya = [y[i] for i in ii]
        fa, fb = prf(ya, [a[i] for i in ii], LABELS)["macro_f1"], prf(ya, [b[i] for i in ii], LABELS)["macro_f1"]
        if fa is not None and fb is not None:
            diffs.append(fa - fb)
    return [float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))]


# ---- policy --------------------------------------------------------------------------------------------------------------------
def reward(outcome: dict[str, Any], w: dict[str, float]) -> float:
    r = float(-w["latency_per_s"] * outcome["latency_s"] - w["cost_per_usd"] * outcome["cost_usd"])
    if outcome["correct"]:
        r += w["success"]
    elif outcome["status"] == "recovered":
        r += w["wrong_accepted"]
    return r


def ctx_of(row: dict[str, Any], category: str, attempt: int, failed: frozenset[str]) -> PolicyContext:
    return PolicyContext(row["key"], None, category, {**row["signals"], "attempt_index": attempt}, failed, attempt, frozenset(ACTIONS))


def fit_scale(rows: list[dict[str, Any]]) -> dict[str, tuple[float, float]]:
    cols: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        v = context_vector(ctx_of(r, "F1", 0, frozenset()), {})
        for k, x in zip(CTX_FEATURES, v, strict=True):
            if k in ("blur_score", "skew_abs", "contrast", "noise", "ocr_conf", "attempt_index") and not math.isnan(x):
                cols[k].append(float(x))
    return {k: (float(np.mean(v)), float(np.std(v)) or 1.0) for k, v in cols.items() if v}


def context_matrix(row: dict[str, Any], category: str, attempt: int, scale: dict[str, tuple[float, float]]) -> np.ndarray:
    return context_vector(ctx_of(row, category, attempt, frozenset()), scale)


def train_bandit(rows: list[dict[str, Any]], cats: list[str], cfg: dict[str, Any]) -> BanditPolicy:
    """Offline replay of the train log: at each step the bandit picks an arm and learns only that arm's reward, as it would online."""
    b, w = cfg["bandit"], cfg["bandit"]["reward"]
    held = [(r, c) for r, c in zip(rows, cats, strict=True) if c in EXPLAINED]
    scale = fit_scale([r for r, _ in held])
    arms = (*ACTIONS, STOP)
    bandit = LinUCB(arms, len(CTX_FEATURES), alpha=float(b["train_alpha"]), ridge=float(b["ridge"]))
    rewards = {i: {a: reward(r["outcomes"][a], w) for a in ACTIONS} for i, (r, _c) in enumerate(held)}
    samples: list[tuple[int, int, frozenset[str]]] = []  # (row index, attempt, actions already tried)
    for i, (r, _c) in enumerate(held):
        samples.append((i, 0, frozenset()))
        for a1 in ACTIONS:  # second attempt: only after the first failed to produce a correct value
            if not r["outcomes"][a1]["correct"]:
                samples.append((i, 1, frozenset({a1})))
    rng = np.random.default_rng(int(b["seed"]))
    for _ in range(int(b["passes"])):
        for k in rng.permutation(len(samples)):
            i, attempt, tried = samples[int(k)]
            r, c = held[i]
            x = context_vector(ctx_of(r, c, attempt, tried), scale)
            valid = [a for a in RulePolicy.ORDER.get(c, ()) if a in ACTIONS and a not in tried]
            if not valid:
                continue
            pick = max((*valid, STOP), key=lambda a: bandit.score(a, x))
            bandit.update(pick, x, 0.0 if pick == STOP else rewards[i][pick])
    bandit.alpha = float(b["alpha"])
    return BanditPolicy(bandit, scale)


def play(policy: Any, row: dict[str, Any], category: str, w: dict[str, float], max_attempts: int) -> dict[str, float]:
    """One held field, one policy, the logged outcomes: the offline value of that policy on that field."""
    tried: set[str] = set()
    out = {"reward": 0.0, "correct": 0.0, "wrong": 0.0, "latency_s": 0.0, "attempts": 0.0}
    for attempt in range(max_attempts):
        ctx = ctx_of(row, category, attempt, frozenset(tried))
        choice = policy.select(ctx)
        if choice is None:
            break
        o = row["outcomes"][choice.action_id]
        tried.add(choice.action_id)
        out["attempts"] += 1
        out["latency_s"] += o["latency_s"]
        out["reward"] += reward(o, w)
        if o["status"] == "recovered":  # the gate accepted a value: the field is done
            out["correct" if o["correct"] else "wrong"] += 1
            break
    return out


class _Random:
    """Ablation: a valid action chosen at random (TRD 11.4 'random recovery selection'); the expected value is taken over seeded draws."""
    name = "random"

    def __init__(self, seed: int) -> None:
        self.rng = np.random.default_rng(seed)

    def select(self, ctx: PolicyContext) -> Any:
        from app.healing.policy import ActionChoice
        valid = [a for a in RulePolicy.ORDER.get(ctx.category, ()) if a in ctx.available and a not in ctx.failed_actions]
        return ActionChoice(str(self.rng.choice(valid))) if valid else None


def offline_value(policy_factory: Any, rows: list[dict[str, Any]], cats: list[str], w: dict[str, float], max_attempts: int, repeats: int = 1) -> dict[str, float]:
    tot: dict[str, float] = defaultdict(float)
    n = 0
    for rep in range(repeats):
        pol = policy_factory(rep)
        for r, c in zip(rows, cats, strict=True):
            if c not in EXPLAINED:
                continue
            for k, v in play(pol, r, c, w, max_attempts).items():
                tot[k] += v
            n += 1
    return {k: v / n for k, v in tot.items()} | {"fields": n / repeats}


# ---- pipeline ------------------------------------------------------------------------------------------------------------------
def run(train_dir: Path, dev_dir: Path, out_root: Path = RESULTS_DIR) -> Path:
    cfg = dict(load_yaml_config()["learning"])
    max_attempts = int(load_yaml_config()["healing"]["max_retries_per_field"])
    tr_eps, dv_eps = load_episodes(train_dir), load_episodes(dev_dir)
    tr, dv = flatten(tr_eps), flatten(dv_eps)
    t0 = time.perf_counter()
    model = fit_forest(tr, cfg)
    oof = oof_predictions(tr, cfg)
    policy = train_bandit(tr, oof, cfg)
    diag = LearnedDiagnoser(model, float(cfg["min_confidence"]))
    # --- check on the dev log
    y = [r["label"] for r in dv]
    rules_pred = effective(dv, [r["rules"] for r in dv])
    clf_pred = effective(dv, [_category(diag, r) for r in dv])
    seed = int(cfg["bandit"]["seed"])
    diag_report = {
        "labels": Counter(y), "rules": {**prf(y, rules_pred, LABELS), "confusion": confusion(y, rules_pred)},
        "classifier": {**prf(y, clf_pred, LABELS), "confusion": confusion(y, clf_pred), "calibration": calibration(diag, dv)},
        "macro_f1_classifier_minus_rules_ci95": boot_macro_f1_diff(dv, clf_pred, rules_pred, 1000, seed),
        "train_oof_macro_f1": prf([r["label"] for r in tr], effective(tr, oof), LABELS)["macro_f1"],
        "note": "Labels: F5 = the page does not print the field; F1 = the page was degraded by an injected fault; NONE = a clean page. The field's name is not a feature.",
    }
    w = cfg["bandit"]["reward"]
    pol_cats = clf_pred
    rules_pol, bandit_pol = RulePolicy(), policy
    rule_cats = rules_pred
    policy_report = {
        "setting": "offline replay of the dev log; max attempts per field = healing.max_retries_per_field",
        "rules_policy_with_rules_diagnosis": offline_value(lambda _i: rules_pol, dv, rule_cats, w, max_attempts),
        "rules_policy_with_classifier": offline_value(lambda _i: rules_pol, dv, pol_cats, w, max_attempts),
        "bandit_with_classifier": offline_value(lambda _i: bandit_pol, dv, pol_cats, w, max_attempts),
        "random_with_classifier": offline_value(lambda i: _Random(seed + i), dv, pol_cats, w, max_attempts, repeats=50),
        "oracle_best_single_action": {"note": "upper bound: the better of the two logged actions per field, at the first attempt", "reward": float(np.mean(
            [max(reward(r["outcomes"][a], w) for a in ACTIONS) for r, c in zip(dv, pol_cats, strict=True) if c in EXPLAINED] or [0.0]))},
        "arm_scores_note": "STOP scores exactly 0 at inference; an action is chosen only when its predicted reward is above 0.",
    }
    # save the models, then the report
    d = model_dir()
    d.mkdir(parents=True, exist_ok=True)
    diag_path, pol_path = d / str(cfg["diagnosis_model"]), d / str(cfg["policy_model"])
    diag_text = json.dumps(model.to_json(), separators=(",", ":"), sort_keys=True) + "\n"
    pol_text = json.dumps(policy.to_json(), separators=(",", ":"), sort_keys=True) + "\n"
    diag_path.write_text(diag_text)
    pol_path.write_text(pol_text)
    started = datetime.now(UTC)
    run_id = f"learn-{started.strftime('%Y%m%dT%H%M%SZ')}-{sha256(diag_text.encode() + pol_text.encode())[:8]}"
    out = out_root / run_id
    out.mkdir(parents=True)
    report = {"diagnosis": diag_report, "policy": policy_report}
    (out / "report.json").write_text(json.dumps(report, indent=1, sort_keys=True, default=lambda o: dict(o)) + "\n")
    manifest = {"run_id": run_id, "kind": "learn", "started_at": started.isoformat(), "wall_seconds": round(time.perf_counter() - t0, 1), "git": git_state(),
                "config": {"learning": cfg, "healing_max_retries_per_field": max_attempts, "sha256": sha256(canonical_json(load_yaml_config()).encode())},
                "train_episodes": {"run": train_dir.name, "sha256": sha256((train_dir / "episodes.jsonl").read_bytes()), "fields": len(tr)},
                "dev_episodes": {"run": dev_dir.name, "sha256": sha256((dev_dir / "episodes.jsonl").read_bytes()), "fields": len(dv)},
                "models": {str(cfg["diagnosis_model"]): sha256(diag_text.encode()), str(cfg["policy_model"]): sha256(pol_text.encode())},
                "features": list(FEATURES), "context_features": list(CTX_FEATURES), "actions": list(ACTIONS),
                "caveats": ["Synthetic data; F1 image faults only, so the classifier separates degraded pages from clean ones and absent fields. F2 to F4 are untested.",
                            "Two actions (R1, R2) can run in this setup, so the policy can only reorder them or decline to retry."]}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    (out / "report.md").write_text(render_report(report, run_id))
    return out


def render_report(rep: dict[str, Any], run_id: str) -> str:
    d, p = rep["diagnosis"], rep["policy"]
    f = lambda x: "n/a" if x is None else f"{x:.3f}"  # noqa: E731
    lines = [f"# {run_id}", "", "Synthetic data, dev split, F1 faults only. A check on the dev log, not a result.", "", "## Diagnosis (held fields, dev)", "",
             f"Labels: {dict(d['labels'])}", "", "| | Rules | Classifier |", "|---|---|---|",
             f"| Macro-F1 | {f(d['rules']['macro_f1'])} | {f(d['classifier']['macro_f1'])} |", f"| Accuracy | {f(d['rules']['accuracy'])} | {f(d['classifier']['accuracy'])} |"]
    for c in LABELS:
        lines.append(f"| F1 score, {c} | {f(d['rules']['per_class'][c]['f1'])} | {f(d['classifier']['per_class'][c]['f1'])} |")
    lo, hi = d["macro_f1_classifier_minus_rules_ci95"]
    lines += ["", f"Macro-F1, classifier minus rules: 95% interval [{lo:+.3f}, {hi:+.3f}] (documents resampled).", "",
              f"Classifier calibration: expected calibration error {f(d['classifier']['calibration']['ece'])}.", "", "Confusion (rows true, columns predicted):", ""]
    for name in ("rules", "classifier"):
        lines += [f"**{name}**", "", "```", json.dumps(d[name]["confusion"], sort_keys=True), "```", ""]
    lines += ["## Recovery policy (offline replay, dev)", "", "| Policy | Reward / field | Correct | Wrong accepted | Seconds | Attempts |", "|---|---|---|---|---|---|"]
    for k in ("rules_policy_with_rules_diagnosis", "rules_policy_with_classifier", "bandit_with_classifier", "random_with_classifier"):
        v = p[k]
        lines.append(f"| {k.replace('_', ' ')} | {f(v['reward'])} | {f(v['correct'])} | {f(v['wrong'])} | {f(v['latency_s'])} | {f(v['attempts'])} |")
    lines += ["", f"Oracle (best logged action per field, first attempt): reward {f(p['oracle_best_single_action']['reward'])}.", ""]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="Train the diagnosis classifier and the bandit policy; check them on dev.")
    ap.add_argument("--train", type=Path, default=None)
    ap.add_argument("--dev", type=Path, default=None)
    a = ap.parse_args()
    out = run(a.train or latest_episodes("train"), a.dev or latest_episodes("dev"))
    print(f"Saved {out}")
    print((out / "report.md").read_text())


if __name__ == "__main__":
    main()
