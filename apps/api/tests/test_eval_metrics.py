"""The metric definitions (PRD 11.2), checked against values worked out by hand on a six-slot document."""
from __future__ import annotations

from typing import Any

import pytest
from eval.metrics.definitions import add_counts, case_counts, risk_coverage, value
from eval.metrics.truth import canon, truth_slots

FAULT_F1 = {"fault": "blur", "severity": "medium", "category": "F1"}


def rec(slot: str, truth: str | None, first: str | None, first_status: str, val: str | None, status: str, accepted: bool, *, attempts: int = 0,
        diag: str | None = None, conf: float | None = None) -> dict[str, Any]:
    return {"slot": slot, "key": slot.split(".")[-1], "truth": truth, "first_value": first, "first_status": first_status, "value": val, "status": status,
            "accepted": accepted, "attempts": attempts, "recovered": status == "recovered", "confidence": conf,
            "diagnoses": [{"category": diag, "detector": "rules"}] if diag else [], "actions": [], "outcomes": []}


@pytest.fixture()
def doc() -> list[dict[str, Any]]:
    return [
        rec("total", "T1", "T1", "verified", "T1", "verified", True, conf=0.99),                                   # right, verified
        rec("subtotal", "T2", "W2", "verified", "W2", "verified", True, conf=0.90),                                # wrong but verified: a silent failure
        rec("tax", "T3", "W3", "needs_review", "T3", "recovered", True, attempts=1, diag="F1", conf=0.80),         # healed
        rec("invoice_number", "T4", None, "unresolved", None, "unresolved", False, attempts=2, diag="F1"),         # missing, stays missing
        rec("currency", None, None, "unresolved", None, "unresolved", False),                                       # not printed: correctly empty
        rec("customer_name", "T6", "T6", "needs_review", "T6", "needs_review", False, attempts=1, diag="F3", conf=0.70),  # right but flagged: false alarm
    ]


def test_counts_for_a_gate_system(doc: list[dict[str, Any]]) -> None:
    c = case_counts(doc, system="C", fault=FAULT_F1, latency_s=2.0, cost_usd=0.0)
    expect = {"outputs": 4, "tp": 3, "fp": 1, "fn": 2, "accepted": 3, "accepted_correct": 2, "silent": 1, "correct": 3, "correct_not_accepted": 1, "total_has": 1,
              "total_match": 1, "failures": 3, "fail_docs": 1, "fail_docs_flagged": 1, "job_errors": 0, "failures_flagged": 2, "valid_first": 2, "valid_first_flagged": 1, "first_verified": 2, "first_verified_wrong": 1,
              "diag_total": 2, "diag_correct": 2, "attempted": 3, "attempted_success": 1, "recovered": 1, "recovered_correct": 1, "verified": 2, "verified_correct": 1,
              "case_silent": 1, "cases": 1, "latency_s": 2.0}
    for k, v in expect.items():
        assert c[k] == v, k


def test_every_metric_matches_the_hand_calculation(doc: list[dict[str, Any]]) -> None:
    s = add_counts([case_counts(doc, system="C", fault=FAULT_F1, latency_s=2.0, cost_usd=0.0)])
    want = {"silent_failure_rate": 1 / 4, "silent_among_accepted": 1 / 3, "field_f1": 6 / 9, "field_precision": 3 / 4, "field_recall": 3 / 5, "total_exact_match": 1.0,
            "detection_recall": 2 / 3, "detection_recall_doc": 1.0, "false_alarm_first_pass": 1 / 2, "false_alarm_final": 1 / 3, "diagnosis_accuracy": 1.0, "recovery_success_rate": 1 / 3,
            "verified_recovery_precision": 1.0, "verified_precision": 1 / 2, "coverage": 3 / 4, "accepted_accuracy": 2 / 3, "latency_per_doc_s": 2.0}
    for m, v in want.items():
        got = value(m, s)
        assert got is not None and got == pytest.approx(v), m


def test_baselines_accept_every_output_and_have_no_gate_counts(doc: list[dict[str, Any]]) -> None:
    a = [{**r, "accepted": r["value"] is not None, "status": "needs_review" if r["value"] else r["status"], "diagnoses": []} for r in doc]
    c = case_counts(a, system="A", fault=FAULT_F1, latency_s=1.0, cost_usd=0.0)
    assert c["accepted"] == c["outputs"] == 4 and c["silent"] == 1  # the only wrong output is accepted too
    assert c["recovered"] == c["verified"] == c["diag_total"] == 0  # these exist only where the gate decides
    assert value("verified_recovery_precision", add_counts([c])) is None  # undefined, never 0


def test_a_clean_document_has_no_failures_and_diagnoses_on_it_are_counted_as_false(doc: list[dict[str, Any]]) -> None:
    c = case_counts(doc, system="C", fault=None, latency_s=1.0, cost_usd=0.0)
    assert c["failures"] == 0 and c["diag_total"] == 0 and c["diag_on_clean"] == 3
    assert value("detection_recall", add_counts([c])) is None


def test_a_value_for_a_field_the_page_does_not_print_is_wrong() -> None:
    r = [rec("currency", None, "INR", "verified", "INR", "verified", True)]
    c = case_counts(r, system="C", fault=None, latency_s=0, cost_usd=0)
    assert c["fp"] == 1 and c["silent"] == 1 and c["tp"] == 0 and c["fn"] == 0  # an invented value is an error even though nothing was missed


def test_risk_coverage_ranks_by_confidence_and_can_start_from_the_gate(doc: list[dict[str, Any]]) -> None:
    pts = risk_coverage(doc, gate_first=False)
    assert [round(p[0], 2) for p in pts] == [0.25, 0.5, 0.75, 1.0]
    assert [p[1] for p in pts] == [1.0, 0.5, pytest.approx(2 / 3), 0.75]  # T1 right, W2 wrong, T3 right, T6 right
    gated = risk_coverage(doc, gate_first=True)
    assert gated[2][0] == 0.75 and gated[2][1] == pytest.approx(2 / 3)  # the first three are exactly the gate's accepted outputs


@pytest.mark.parametrize(("key", "a", "b"), [("total", "10,620.00", "₹10620"), ("invoice_date", "14/03/2025", "2025-03-14"), ("customer_gstin", "27aapfu0939f1zv", "27AAPFU0939F1ZV"),
                                             ("customer_name", "Sharma  Enterprises.", "sharma enterprises"), ("qty", "10", "10.0")])
def test_equivalent_forms_compare_equal(key: str, a: str, b: str) -> None:
    assert canon(key, a) == canon(key, b)


@pytest.mark.parametrize(("key", "a", "b"), [("total", "10,620.00", "10,520.00"), ("invoice_date", "14/03/2025", "14/08/2025"), ("customer_name", "Sharma", "Sharrna")])
def test_different_values_do_not(key: str, a: str, b: str) -> None:
    assert canon(key, a) != canon(key, b)


def test_an_unparseable_amount_never_equals_a_truth() -> None:
    assert canon("total", "10,6x0.00") != canon("total", "10,620.00")
    assert canon("total", "abc") is not None and canon("total", "abc") != "0.00"


def test_truth_slots_number_line_item_rows_from_one() -> None:
    t = {"header": {"total": "5.00", "currency": None}, "line_items": [{"amount": "5.00"}, {"amount": "7.50"}]}
    assert truth_slots(t) == {"total": "5.00", "currency": None, "li1.amount": "5.00", "li2.amount": "7.50"}
