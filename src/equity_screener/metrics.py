"""Pure functions that turn raw model cells into metrics."""

from collections.abc import Iterable, Mapping
from typing import Any, Optional


def as_float(value: Any) -> Optional[float]:
    """Parse numbers in either "1,234.56" or "1.234,56" style.

    Returns None for anything that is not a number, such as "NM" or "".
    """
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if not isinstance(value, str):
        return None

    text = value.strip().replace(" ", "")
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif text.count(",") == 1:
        text = text.replace(",", ".")
    else:
        text = text.replace(",", "")

    try:
        return float(text)
    except ValueError:
        return None


def cagr(start: Optional[float], end: Optional[float], years: int) -> Optional[float]:
    """Compound annual growth rate in percent.

    Undefined (None) when a value is missing, the start is zero
    or the two values have opposite signs.
    """
    if start is None or end is None or start == 0 or years <= 0:
        return None
    ratio = end / start
    if ratio < 0:
        return None
    return (ratio ** (1 / years) - 1) * 100


def cell_value(cells: Mapping[str, Any], cell_id: str) -> Optional[float]:
    return as_float((cells.get(cell_id) or {}).get("value"))


def sum_cells(cells: Mapping[str, Any], cell_ids: Iterable[str]) -> Optional[float]:
    """Sum the numeric cells. None if none of them holds a number."""
    values = [v for v in (cell_value(cells, c) for c in cell_ids) if v is not None]
    return sum(values) if values else None


def net_debt_to_ebitda(
    debt: Optional[float], cash: Optional[float], ebitda: Optional[float]
) -> Optional[float]:
    """Net debt / EBITDA. The source model reports debt with a negative sign."""
    if debt is None or cash is None or not ebitda:
        return None
    return (-debt - cash) / ebitda
