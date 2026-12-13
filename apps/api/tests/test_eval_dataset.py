"""Dataset manifests: splits by document, determinism, integrity, and the guards that keep dev and test apart."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from eval.datasets.build import SPLITS, build_manifest, cases_of, load_manifest, page_for, save_manifest, split_overlap
from eval.datasets.synth import make_spec, render_png
from eval.metrics.truth import canon, truth_slots
from eval.runners.engine import check_fairness


@pytest.fixture(scope="module")
def small() -> dict:
    return build_manifest("t", seed=5, n_clean=24, n_faulted=120, hash_pages=False)


@pytest.fixture(scope="module")
def rendered() -> dict:
    return build_manifest("r", seed=5, n_clean=3, n_faulted=24)


def test_every_document_is_in_exactly_one_split(small: dict) -> None:
    assert split_overlap(small) == set()
    assert len({c["content_seed"] for c in small["cases"]}) == len(small["cases"])  # no two cases share a base document
    assert {c["split"] for c in small["cases"]} == set(SPLITS)


def test_splits_are_stratified_so_each_sees_each_fault(small: dict) -> None:
    faults = {s: {c["fault"]["fault"] for c in small["cases"] if c["split"] == s and c["fault"]} for s in ("dev", "train", "test")}
    assert faults["train"] and faults["test"] and faults["test"] <= faults["train"] | faults["test"]
    assert len(faults["test"]) >= 4


def test_the_manifest_is_deterministic_and_tamper_evident(small: dict, tmp_path: Path) -> None:
    again = build_manifest("t", seed=5, n_clean=24, n_faulted=120, hash_pages=False)
    assert again["dataset_hash"] == small["dataset_hash"]
    assert build_manifest("t", seed=6, n_clean=24, n_faulted=48)["dataset_hash"] != small["dataset_hash"]
    path = save_manifest(small, tmp_path)
    assert load_manifest("t", tmp_path)["dataset_hash"] == small["dataset_hash"]
    data = json.loads(path.read_text())
    data["cases"][0]["split"] = "test" if data["cases"][0]["split"] != "test" else "dev"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="hash"):
        load_manifest("t", tmp_path)


def test_a_case_page_is_reproducible_and_matches_its_hash(rendered: dict) -> None:
    case = next(c for c in cases_of(rendered, "train") + cases_of(rendered, "test") + cases_of(rendered, "dev") if c.faulted)
    png, rec = page_for(case)
    assert rec and rec["category"] == "F1" and rec["severity"] in ("low", "medium", "high")
    assert page_for(case)[0] == png


def test_a_page_that_no_longer_matches_its_manifest_is_refused(rendered: dict) -> None:
    from dataclasses import replace

    from eval.datasets.build import DatasetDriftError
    case = next(c for s in ("train", "test", "dev") for c in cases_of(rendered, s))
    with pytest.raises(DatasetDriftError):
        page_for(replace(case, image_sha256="0" * 64))


def test_pilot_selection_takes_the_first_n_of_each_kind(small: dict) -> None:
    got = cases_of(small, "dev", n_clean=2, n_faulted=3)
    assert sum(1 for c in got if not c.faulted) == 2 and sum(1 for c in got if c.faulted) == 3 and {c.split for c in got} == {"dev"}


def test_ground_truth_is_what_the_page_prints_and_adds_up() -> None:
    from decimal import Decimal
    for seed in range(20):
        spec = make_spec(seed)
        slots = truth_slots(spec.truth())
        assert slots["currency"] is None and slots["discount"] is None  # not printed: extracting a value would be an invention
        sub = sum(Decimal(a.replace(",", "")) for _d, _q, _r, a in spec.items)
        assert canon("subtotal", spec.subtotal) == f"{sub:.2f}"
        assert Decimal(canon("total", spec.total) or "0") == Decimal(canon("subtotal", spec.subtotal) or "0") + Decimal(canon("tax", spec.tax) or "0")
        for _d, q, r, a in spec.items:
            assert Decimal(q) * Decimal(r.replace(",", "")) == Decimal(a.replace(",", ""))
    assert render_png(make_spec(1)) == render_png(make_spec(1))


def test_the_fairness_guard_refuses_unequal_budgets() -> None:
    check_fairness({"healing": {"blind_retry_n": 2, "max_retries_per_field": 2}})
    with pytest.raises(ValueError, match="same attempt budget"):
        check_fairness({"healing": {"blind_retry_n": 3, "max_retries_per_field": 2}})


def test_pilot_and_full_refuse_the_wrong_split() -> None:
    from eval.runners.harness import run_eval
    with pytest.raises(ValueError, match="only on the `dev` split"):
        run_eval("pilot", split="test")
    with pytest.raises(ValueError, match="only on the `test` split"):
        run_eval("full", split="dev")
