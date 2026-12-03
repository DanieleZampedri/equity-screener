import pytest

from equity_screener.currency import ConversionError, static_converter

converter = static_converter({"GBP": 1.30, "EUR": 1.10})


def test_usd_is_unchanged():
    assert converter.to_usd(10, "USD") == 10


def test_major_currency():
    assert converter.to_usd(10, "EUR") == pytest.approx(11)


def test_pence_are_not_pounds():
    assert converter.to_usd(1000, "GBp") == pytest.approx(13)
    assert converter.to_usd(1000, "GBP") == pytest.approx(1300)


def test_unknown_currency_raises():
    with pytest.raises(ConversionError):
        converter.to_usd(1, "XXX")
