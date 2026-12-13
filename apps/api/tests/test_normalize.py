from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from app.processing.normalize_in import (
    amount_norm,
    detect_currency,
    format_indian,
    normalize_vendor,
    parse_amount,
    parse_date,
)


@pytest.mark.parametrize("raw,expected", [
    ("₹1,25,000.00", "125000.00"), ("25,000.00", "25000.00"), ("Rs. 2,500", "2500"), ("18.40", "18.40"),
    ("1.234,56", "1234.56"), ("12,50,00,000.50", "125000000.50"), ("INR 999", "999"), ("-2,500.00", "-2500.00"),
])
def test_parse_amount(raw: str, expected: str) -> None:
    assert parse_amount(raw) == Decimal(expected)


@pytest.mark.parametrize("raw", [None, "", "abc", "12a", "₹", "--"])
def test_parse_amount_rejects_non_amounts(raw: str | None) -> None:
    assert parse_amount(raw) is None


def test_format_indian_grouping() -> None:
    assert format_indian(Decimal("125000")) == "1,25,000.00"
    assert format_indian(Decimal("999.5")) == "999.50"
    assert format_indian(Decimal("12345678.9")) == "1,23,45,678.90"


@given(st.decimals(min_value=Decimal("0"), max_value=Decimal("99999999999.99"), places=2))
def test_amount_round_trip(d: Decimal) -> None:
    assert parse_amount(format_indian(d)) == d


@pytest.mark.parametrize("raw,iso", [
    ("14/03/2026", "2026-03-14"), ("14-03-2026", "2026-03-14"), ("14.03.26", "2026-03-14"), ("2026-03-14", "2026-03-14"),
    ("14 Mar 2026", "2026-03-14"), ("March 14, 2026", "2026-03-14"),
])
def test_parse_date(raw: str, iso: str) -> None:
    assert parse_date(raw) == iso


@pytest.mark.parametrize("raw", ["31/02/2026", "hello", "", None, "99/99/9999"])
def test_parse_date_rejects_impossible(raw: str | None) -> None:
    assert parse_date(raw) is None


def test_currency_and_vendor_and_norm() -> None:
    assert detect_currency("Total ₹25,000") == "INR" and detect_currency("USD 5") == "USD" and detect_currency("nothing") is None
    assert normalize_vendor("  Apex   Office Supplies. ") == "Apex Office Supplies"
    assert amount_norm("2,500.00", "INR") == {"amount": "2500.00", "currency": "INR"}
    assert amount_norm("n/a", "INR") is None
