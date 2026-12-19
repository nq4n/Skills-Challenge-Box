"""Task 2: price formatting (OMR uses 3 decimal places)."""

from utils.money import format_price


def test_format_price_omr_three_decimals():
    assert format_price(2.5) == "OMR 2.500"
    assert format_price(2) == "OMR 2.000"
    assert format_price("1.25") == "OMR 1.250"


def test_format_price_other_currency_two_decimals():
    assert format_price(2.5, "USD") == "USD 2.50"
