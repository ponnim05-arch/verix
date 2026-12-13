"""The analysis layer end to end on hand-built cases: subsets, paired comparisons, Holm, risk-coverage, rendering."""
from __future__ import annotations

from typing import Any

from eval.metrics.analysis import analyse, subsets
from eval.runners.tables import render_tables


def slot(name: str, truth: str, value: str | None, *, accepted: bool, status: str = "verified", first: str | None = None, first_status: str = "verified") -> dict[str, Any]:
    return {"slot": name, "key": name, "truth": truth, "first_value": first if first is not None else value, "first_status": first_status, "value": value, "status": status,
            "accepted": accepted, "attempts": 0, "recovered": False, "confidence": 0.9, "diagnoses": [], "actions": [], "outcomes": []}


def case(i: int, fault: bool, *, wrong_for: tuple[str, ...] = ()) -> dict[str, Any]:
    systems = {}
    for s in ("A", "B", "C"):
        bad = s in wrong_for
        systems[s] = {"records": [slot("total", "10", "11" if bad else "10", accepted=(s != "C" or not bad), status="verified" if not bad or s != "C" else "needs_review"),
                                  slot("tax", "2", "2", accepted=True)],
                      "latency_s": 1.0 + (s == "C"), "cost_usd": 0.0, "error": None}
    return {"case_id": f"c{i}", "fault": {"fault": "blur", "severity": "medium", "category": "F1"} if fault else None, "systems": systems}


def test_subsets_cover_clean_faulted_and_each_fault() -> None:
    cases = [case(0, False), case(1, True), case(2, True)]
    s = subsets(cases)
    assert s["all"] == [0, 1, 2] and s["clean"] == [0] and s["faulted"] == [1, 2] and s["fault:blur"] == [1, 2] and s["severity:medium"] == [1, 2]


def test_a_gate_that_holds_back_wrong_values_lowers_the_silent_rate_and_is_tested() -> None:
    cases = [case(i, i % 2 == 1, wrong_for=("A", "B", "C") if i % 3 == 0 else ()) for i in range(30)]
    cases = [{**c, "systems": {**c["systems"], "A": {**c["systems"]["A"]}}} for c in cases]
    m = analyse(cases, ("A", "B", "C"), resamples=300, seed=1)
    a, c = m["subsets"]["all"]["systems"]["A"], m["subsets"]["all"]["systems"]["C"]
    assert a["silent_failure_rate"]["estimate"] == 10 / 60  # 10 wrong totals out of 60 outputs, all accepted
    assert c["silent_failure_rate"]["estimate"] == 0.0 and c["coverage"]["estimate"] == 50 / 60  # the gate held every wrong total back
    ac = next(r for r in m["comparisons"]["all"] if r["pair"] == "A vs C")
    assert ac["differences"]["silent_failure_rate"]["estimate"] == -10 / 60
    t = ac["tests"]["case_has_silent_failure (McNemar)"]
    assert (t["only_a"], t["only_b"]) == (10.0, 0.0) and t["p"] < 0.01 and t["p_holm"] >= t["p"]
    assert m["subsets"]["all"]["systems"]["A"]["verified_recovery_precision"]["estimate"] is None  # needs a gate
    assert m["risk_coverage"]["C_gate_first"]["points"][-1][0] == 1.0


def test_tables_are_generated_from_the_saved_numbers_only() -> None:
    cases = [case(i, i % 2 == 1) for i in range(6)]
    text = render_tables(analyse(cases, ("A", "B", "C"), resamples=100, seed=1), title="t")
    assert "Silent failure rate" in text and "Paired comparisons on `all`" in text and "fault:" not in text and "| blur |" in text
