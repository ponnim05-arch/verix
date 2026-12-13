"""Row alignment: scoring follows what is printed, not the index an extractor happened to give a row."""
from __future__ import annotations

from eval.metrics.records import align_rows

TRUTH = [
    {"description": "steel bolts", "qty": "10", "unit_price": "300.00", "amount": "3000.00"},
    {"description": "copper wire", "qty": "20", "unit_price": "300.00", "amount": "6000.00"},
    {"description": "paper rolls", "qty": "5", "unit_price": "40.00", "amount": "200.00"},
]


def row(t: dict[str, str]) -> dict[str, set[str]]:
    return {k: {v} for k, v in t.items()}


def test_rows_in_order_keep_their_slots() -> None:
    assert align_rows({1: row(TRUTH[0]), 2: row(TRUTH[1]), 3: row(TRUTH[2])}, TRUTH) == {1: "li1", 2: "li2", 3: "li3"}


def test_a_dropped_row_does_not_shift_the_rows_after_it() -> None:
    got = align_rows({1: row(TRUTH[0]), 2: row(TRUTH[2])}, TRUTH)  # the extractor lost row 2 and called the last row "2"
    assert got == {1: "li1", 2: "li3"}  # row 2 is then a missing output, not three wrong ones


def test_a_garbled_row_stays_in_its_own_slot_so_it_counts_as_wrong() -> None:
    bad = {"description": {"coppen wine"}, "qty": {"20"}, "unit_price": {"399.00"}, "amount": {"6000.00"}}  # two cells match: matched by content
    assert align_rows({1: row(TRUTH[0]), 2: bad}, TRUTH)[2] == "li2"
    worse = {"description": {"xx"}, "qty": {"9"}, "unit_price": {"1.00"}, "amount": {"2.00"}}  # nothing matches: falls back to its own position
    assert align_rows({1: row(TRUTH[0]), 2: worse}, TRUTH)[2] == "li2"


def test_an_invented_row_is_an_extra_and_never_matches_a_truth_row() -> None:
    got = align_rows({1: row(TRUTH[0]), 2: row(TRUTH[1]), 3: row(TRUTH[2]), 4: {"description": {"ghost"}, "qty": {"1"}, "unit_price": {"1.00"}, "amount": {"1.00"}}}, TRUTH)
    assert got[4] == "x4"
