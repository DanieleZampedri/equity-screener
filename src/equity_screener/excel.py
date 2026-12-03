"""Reading tickers from and writing results to the Excel model."""

from pathlib import Path
from typing import Optional

from openpyxl.styles import PatternFill
from openpyxl.workbook import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from . import config

FILL_OK = PatternFill("solid", start_color="FFFFFF", end_color="FFFFFF")
FILL_MISSING = PatternFill("solid", start_color="F1A983", end_color="F1A983")


def sector_sheets(workbook: Workbook) -> list[str]:
    return [name for name in workbook.sheetnames if name not in config.SHEETS_TO_SKIP]


def read_tickers(sheet: Worksheet) -> list[tuple[int, str]]:
    """Return (row, ticker) pairs."""
    rows = sheet.iter_rows(
        min_row=config.FIRST_DATA_ROW,
        min_col=config.TICKER_COLUMN,
        max_col=config.TICKER_COLUMN,
        values_only=True,
    )
    return [
        (number, str(value).strip())
        for number, (value,) in enumerate(rows, start=config.FIRST_DATA_ROW)
        if value is not None and str(value).strip()
    ]


def write_result(sheet: Worksheet, row: int, result: Optional[dict]) -> None:
    """Write one row. Missing values become 0 in a highlighted cell."""
    offset = config.SHEET_COLUMN_OFFSET.get(sheet.title, 0)
    for field, column in config.COLUMN_MAP.items():
        value = (result or {}).get(field)
        cell = sheet.cell(row=row, column=column + offset)
        cell.value = 0 if value is None else value
        cell.fill = FILL_MISSING if value is None else FILL_OK


def safe_save(workbook: Workbook, path: Path) -> None:
    """Save through a temporary file so a failure leaves the original intact."""
    temporary = path.with_suffix(".tmp.xlsx")
    try:
        workbook.save(temporary)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
