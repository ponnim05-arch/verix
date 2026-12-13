"""Validators: seeded errors must be caught, correct documents must pass, nothing is modified."""
from __future__ import annotations

import dataclasses
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st
from vhelpers import GOOD, GOOD_ITEMS, make_ctx

from app.processing.types import Word
from app.validators.aggregate import aggregate, build_verifiers, run_all
from app.validators.base import ValidatorConfig
from app.validators.gst import gstin_checksum_ok


def status(ctx, key: str, name: str, row: int | None = None) -> str:  # type: ignore[no-untyped-def]
    res = run_all(ctx)
    for f in ctx.fields:
        if f.key == key and f.row_no == row:
            return res[f.field_id][name].status if name in res[f.field_id] else "na"
    raise KeyError(key)


def test_clean_document_passes_everything() -> None:
    ctx = make_ctx(GOOD, GOOD_ITEMS, currency="INR")
    res = run_all(ctx)
    for f in ctx.fields:
        r = res[f.field_id]
        assert all(v.status != "fail" for v in r.values()), (f.key, r)
        assert r["schema"].status == "pass" and r["grounding"].status == "pass" and r["crossengine"].status == "pass"
        assert aggregate(r, ctx.config).eligible, (f.key, r)


def test_seeded_digit_change_in_total_is_caught() -> None:
    ctx = make_ctx({**GOOD, "total": "10720.00"}, GOOD_ITEMS, currency="INR")
    assert status(ctx, "total", "arithmetic") == "fail"
    assert status(ctx, "subtotal", "arithmetic") == "pass"  # supported by the line-item sum, so not blamed
    res = run_all(ctx)
    total = next(f for f in ctx.fields if f.key == "total")
    assert not aggregate(res[total.field_id], ctx.config).eligible


def test_seeded_dropped_line_item_is_caught() -> None:
    ctx = make_ctx(GOOD, GOOD_ITEMS[:1], currency="INR")  # the 6,000 row is missing
    assert status(ctx, "amount", "arithmetic", row=1) == "fail"
    assert status(ctx, "subtotal", "arithmetic") == "fail"  # cannot tell which side is wrong, so neither is trusted
    assert status(ctx, "total", "arithmetic") == "pass"  # subtotal + tax = total still holds


def test_row_arithmetic_blames_qty_and_price_not_a_supported_amount() -> None:
    ctx = make_ctx(GOOD, [("Steel bolts", "11", "300.00", "3000.00"), GOOD_ITEMS[1]], currency="INR")
    assert status(ctx, "qty", "arithmetic", row=1) == "fail"
    assert status(ctx, "unit_price", "arithmetic", row=1) == "fail"
    assert status(ctx, "amount", "arithmetic", row=1) == "pass"  # the line-amount sum supports it


def test_absent_tax_and_discount_are_not_invented_but_checked_as_nothing() -> None:
    ctx = make_ctx({**GOOD, "tax": None, "total": "9000.00"}, GOOD_ITEMS, currency="INR")
    assert status(ctx, "total", "arithmetic") == "pass"
    tax = next(f for f in ctx.fields if f.key == "tax")
    assert tax.value_raw is None  # nothing was written


def test_unreadable_amount_fails_schema() -> None:
    ctx = make_ctx({**GOOD, "total": "1O,62O.00"}, GOOD_ITEMS, currency="INR")
    assert status(ctx, "total", "schema") == "fail"


@pytest.mark.parametrize(("date_raw", "expected"), [("14/03/2025", "pass"), ("31/02/2025", "fail"), ("14/03/2090", "fail"), ("14/03/1950", "fail")])
def test_date_schema(date_raw: str, expected: str) -> None:
    assert status(make_ctx({**GOOD, "invoice_date": date_raw}), "invoice_date", "schema") == expected


def test_grounding_fails_when_value_not_in_cited_region() -> None:
    ctx = make_ctx(GOOD, GOOD_ITEMS, currency="INR")
    moved = tuple(Word("99999.00" if w.text == "10620.00" else w.text, w.bbox) for w in ctx.words[1])
    ctx = dataclasses.replace(ctx, words={1: moved})
    assert status(ctx, "total", "grounding") == "fail"


def test_grounding_without_bbox_needs_page_match() -> None:
    ctx = make_ctx(GOOD)
    fv = next(f for f in ctx.fields if f.key == "total")
    ctx = dataclasses.replace(ctx, fields=tuple(dataclasses.replace(f, bbox=None) if f is fv else f for f in ctx.fields))
    assert status(ctx, "total", "grounding") == "pass"
    ctx = dataclasses.replace(ctx, words={1: tuple(w for w in ctx.words[1] if w.text != "10620.00")})
    assert status(ctx, "total", "grounding") == "fail"


def test_crossengine_disagreement_blocks_and_missing_second_reading_does_not_count_as_pass() -> None:
    ctx = make_ctx(GOOD, GOOD_ITEMS, currency="INR", alt_override={"d:total": "10620.88"})
    assert status(ctx, "total", "crossengine") == "fail"
    total = next(f for f in ctx.fields if f.key == "total")
    assert not aggregate(run_all(ctx)[total.field_id], ctx.config).eligible
    solo = make_ctx(GOOD, GOOD_ITEMS, currency="INR", alt=False)
    total = next(f for f in solo.fields if f.key == "total")
    v = aggregate(run_all(solo)[total.field_id], solo.config)
    assert not v.eligible and "independent" in v.reasons[0].lower()  # grounding alone is not enough
    lax = ValidatorConfig(require_independent_soft_pass=False)
    assert aggregate(run_all(dataclasses.replace(solo, config=lax))[total.field_id], lax).eligible


def test_gstin_checksum() -> None:
    assert gstin_checksum_ok("27AAPFU0939F1ZV")
    assert not gstin_checksum_ok("27AAPFU0939F1ZX")
    assert not gstin_checksum_ok("27AAPFU0939F1")


def test_gst_consistency_is_advisory_not_blocking() -> None:
    ctx = make_ctx({**GOOD, "tax": "1500.00", "total": "10500.00"}, GOOD_ITEMS, currency="INR")  # 16.67%: not a slab
    assert status(ctx, "tax", "gst_consistency") == "fail"
    tax = next(f for f in ctx.fields if f.key == "tax")
    assert aggregate(run_all(ctx)[tax.field_id], ctx.config).eligible  # advisory only
    off = dataclasses.replace(ctx, config=ValidatorConfig(gst_consistency_enabled=False))
    assert status(off, "tax", "gst_consistency") == "na"


def test_context_is_read_only() -> None:
    ctx = make_ctx(GOOD)
    with pytest.raises(dataclasses.FrozenInstanceError):
        ctx.category = "x"  # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        ctx.fields[0].value_raw = "x"  # type: ignore[misc]
    with pytest.raises(TypeError):
        ctx._by_key["vendor"] = ctx.fields[0]  # type: ignore[index]


def test_verifiers_do_not_touch_the_database() -> None:
    """Invariant 4 (structural): the validator package imports no persistence layer."""
    import pathlib

    for p in pathlib.Path("app/validators").glob("*.py"):
        src = p.read_text()
        assert "sqlalchemy" not in src and "app.db" not in src, p


def test_all_default_verifiers_present() -> None:
    assert {v.name for v in build_verifiers(ValidatorConfig())} == {"schema", "arithmetic", "grounding", "legibility", "crossengine", "gstin", "gst_consistency"}


money = st.decimals(min_value=Decimal("0.01"), max_value=Decimal("99999.99"), places=2)


@given(sub=money, tax=money, delta=st.decimals(min_value=Decimal("-5"), max_value=Decimal("5"), places=2))
def test_total_tolerance_property(sub: Decimal, tax: Decimal, delta: Decimal) -> None:
    total = sub + tax + delta
    if total < 0:
        return
    ctx = make_ctx({"subtotal": f"{sub}", "tax": f"{tax}", "total": f"{total}"}, currency="INR")
    holds = abs(delta) <= Decimal("0.01")
    assert (status(ctx, "total", "arithmetic") == "pass") == holds


def test_legibility_blocks_agreeing_but_unclear_readings() -> None:
    """Two readings of the same smeared pixels can agree on the same wrong text; low word confidence must still hold the value."""
    ctx = make_ctx({"total": "10620.00"}, currency="INR")
    unclear = tuple(Word(w.text, w.bbox, 0.40) for w in ctx.words[1])
    ctx = dataclasses.replace(ctx, words={1: unclear}, alt_words={1: unclear})
    assert status(ctx, "total", "crossengine") == "pass"  # the readings agree...
    assert status(ctx, "total", "legibility") == "fail"
    total = next(f for f in ctx.fields if f.key == "total")
    v = aggregate(run_all(ctx)[total.field_id], ctx.config)
    assert not v.eligible and v.hard_failed == ("legibility",)  # ...but the value is not gate-eligible


def test_legibility_passes_for_text_layer_confidence() -> None:
    assert status(make_ctx(GOOD, GOOD_ITEMS, currency="INR"), "total", "legibility") == "pass"


def test_a_name_that_is_a_gstin_fails_schema() -> None:
    ctx = make_ctx({**GOOD, "vendor": "22TXFHK7503A1Z3"}, GOOD_ITEMS, currency="INR")
    assert status(ctx, "vendor", "schema") == "fail"


def test_an_amount_with_another_decimal_mark_than_the_page_fails_schema() -> None:
    ctx = make_ctx(GOOD, [("Steel bolts", "9", "503,25", "4529.25")], currency="INR")
    assert status(ctx, "unit_price", "schema", 1) == "fail"
    assert status(ctx, "subtotal", "schema") == "pass"


def test_a_page_that_uses_decimal_commas_throughout_is_not_penalised() -> None:
    eu = {**GOOD, "subtotal": "9000,00", "tax": "1620,00", "total": "10620,00"}
    ctx = make_ctx(eu, [("Steel bolts", "9", "503,25", "4529,25")], currency="INR")
    assert status(ctx, "unit_price", "schema", 1) == "pass"


def test_a_value_touching_the_page_edge_may_be_cut_off_and_fails_schema() -> None:
    ctx = make_ctx(GOOD, GOOD_ITEMS, currency="INR")
    v = next(f for f in ctx.fields if f.key == "vendor")
    cut = dataclasses.replace(v, bbox=(0.0, v.bbox[1], 0.27, v.bbox[3]))  # type: ignore[index]
    ctx2 = dataclasses.replace(ctx, fields=tuple(cut if f.key == "vendor" else f for f in ctx.fields))
    assert status(ctx2, "vendor", "schema") == "fail"
