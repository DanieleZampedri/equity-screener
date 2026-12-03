"""Builds the metrics of one ticker from its valuation workbooks."""

import logging
from typing import Callable, Optional

from . import config
from .currency import ConversionError, UsdConverter
from .metrics import as_float, cagr, cell_value, net_debt_to_ebitda, sum_cells
from .providers import Provider

log = logging.getLogger(__name__)

Result = dict[str, Optional[float]]


def _fair_value(workbook: dict, converter: UsdConverter, ticker: str) -> Optional[float]:
    value = as_float(workbook["named_values"].get("fv_mid"))
    if value is None:
        return None
    try:
        return converter.to_usd(value, workbook["properties"]["trading_currency"])
    except ConversionError as exc:
        # Better a missing value than a number in the wrong currency.
        log.warning("[%s] %s", ticker, exc)
        return None


def parse_dcf(workbook: dict, converter: UsdConverter, ticker: str) -> Result:
    cells = workbook["sheets"][config.DCF_SHEET]["cells"]
    ebitda_start = sum_cells(cells, config.EBITDA_PAST_START_CELLS)
    ebitda_end = sum_cells(cells, config.EBITDA_PAST_END_CELLS)
    return {
        "fair_value": _fair_value(workbook, converter, ticker),
        "ebitda_cagr_past": cagr(ebitda_start, ebitda_end, config.CAGR_YEARS),
        "ebitda_cagr_next": cagr(
            cell_value(cells, config.EBITDA_NEXT_START_CELL),
            cell_value(cells, config.EBITDA_NEXT_END_CELL),
            config.CAGR_YEARS,
        ),
        "fcf_cagr": as_float(workbook["named_values"].get("_unlevered_fcf_5y_cagr")),
        "net_debt_to_ebitda": net_debt_to_ebitda(
            cell_value(cells, config.DEBT_CELL),
            cell_value(cells, config.CASH_CELL),
            ebitda_end,
        ),
    }


def extract(
    ticker: str,
    sheet_name: str,
    provider: Provider,
    converter: UsdConverter,
    pause: Callable[[], None] = lambda: None,
) -> Optional[Result]:
    """Return the metrics of a ticker, or None if its DCF model is unavailable."""
    dcf = provider.fetch(ticker, config.SLUG_DCF)
    if dcf is None:
        return None
    try:
        result = parse_dcf(dcf, converter, ticker)
    except (KeyError, TypeError) as exc:
        log.error("[%s] malformed DCF workbook: missing %s", ticker, exc)
        return None

    pause()
    slug = config.SLUG_PB if sheet_name in config.SHEETS_USING_PB else config.SLUG_EV_EBITDA
    multiple = provider.fetch(ticker, slug)
    result["multiple_value"] = None
    if multiple is not None:
        try:
            result["multiple_value"] = _fair_value(multiple, converter, ticker)
        except (KeyError, TypeError) as exc:
            log.error("[%s] malformed %s workbook: missing %s", ticker, slug, exc)
    return result
