"""Conversion of fair values to USD."""

from collections.abc import Callable

# Some exchanges quote prices in a minor unit (1/100 of the currency).
MINOR_UNITS = {"GBp": "GBP", "GBX": "GBP", "ILA": "ILS", "ZAc": "ZAR"}

Convert = Callable[[float, str, str], float]


class ConversionError(Exception):
    """Raised when an amount cannot be converted."""


class UsdConverter:
    def __init__(self, convert: Convert) -> None:
        self._convert = convert

    def to_usd(self, amount: float, currency: str) -> float:
        if currency in MINOR_UNITS:
            amount, currency = amount / 100, MINOR_UNITS[currency]
        currency = currency.upper()
        if currency == "USD":
            return float(amount)
        try:
            return float(self._convert(amount, currency, "USD"))
        except Exception as exc:
            raise ConversionError(f"cannot convert {currency} to USD: {exc}") from exc


def static_converter(rates_to_usd: dict[str, float]) -> UsdConverter:
    """Converter with fixed rates."""

    def convert(amount: float, source: str, _target: str) -> float:
        return amount * rates_to_usd[source]

    return UsdConverter(convert)
