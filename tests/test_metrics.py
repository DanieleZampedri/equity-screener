import pytest

from equity_screener.metrics import as_float, cagr, net_debt_to_ebitda, sum_cells


@pytest.mark.parametrize("raw, expected", [
    (3, 3.0), ("1,234.56", 1234.56), ("1.234,56", 1234.56), ("12,5", 12.5),
    ("NM", None), ("", None), (None, None), (True, None),
])
def test_as_float(raw, expected):
    assert as_float(raw) == expected


def test_cagr():
    assert cagr(100, 146.41, 4) == pytest.approx(10.0)


@pytest.mark.parametrize("start, end", [(0, 10), (None, 10), (10, None), (-5, 10)])
def test_cagr_undefined(start, end):
    assert cagr(start, end, 4) is None


def test_sum_cells_ignores_non_numbers():
    cells = {"A1": {"value": 2}, "A2": {"value": "NM"}, "A3": {"value": 3}}
    assert sum_cells(cells, ["A1", "A2", "A3", "A4"]) == 5
    assert sum_cells(cells, ["A2"]) is None


def test_net_debt_to_ebitda():
    assert net_debt_to_ebitda(debt=-500, cash=100, ebitda=200) == 2.0
    assert net_debt_to_ebitda(debt=-500, cash=100, ebitda=0) is None
