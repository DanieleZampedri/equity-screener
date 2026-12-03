"""Static configuration: workbook layout, API slugs and timing."""

from dataclasses import dataclass

# Layout of the Excel model
FIRST_DATA_ROW = 5
TICKER_COLUMN = 3  # column C
SHEETS_TO_SKIP = frozenset({"TOTAL SCORES", "Set up", "Company names", "Database"})
SHEET_COLUMN_OFFSET = {"Real Estate": 1}  # this sheet has one extra column
COLUMN_MAP = {
    "fair_value": 8,               # H
    "multiple_value": 12,          # L
    "ebitda_cagr_past": 26,        # Z
    "ebitda_cagr_next": 29,        # AC
    "fcf_cagr": 32,                # AF
    "net_debt_to_ebitda": 35,      # AI
}

# Valuation workbooks
SLUG_DCF = "dcf-growth-exit-5yr"
SLUG_EV_EBITDA = "ebitda-multiples"
SLUG_PB = "pb-multiples"
SHEETS_USING_PB = frozenset({"Financials", "Real Estate"})

# Cells of the DCF workbook
DCF_SHEET = "5 Year DCF - Growth Exit"
EBITDA_PAST_START_CELLS = tuple(f"D{r}" for r in range(256, 269)) + ("D254", "D96")
EBITDA_PAST_END_CELLS = tuple(f"I{r}" for r in range(256, 269)) + ("I254", "I96")
EBITDA_NEXT_START_CELL = "E368"
EBITDA_NEXT_END_CELL = "I368"
DEBT_CELL = "E224"
CASH_CELL = "E222"
CAGR_YEARS = 4


@dataclass(frozen=True)
class Pacing:
    """Delays (seconds) used to avoid overloading the data source."""

    batch_size: int = 30
    between_requests: tuple[float, float] = (0.5, 0.8)
    between_tickers: tuple[float, float] = (0.8, 1.2)
    between_batches: tuple[float, float] = (2.0, 3.0)


NO_DELAY = Pacing(between_requests=(0, 0), between_tickers=(0, 0), between_batches=(0, 0))
