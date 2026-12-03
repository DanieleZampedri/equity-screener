"""Generate the fictional dataset and Excel model used by the demo.

Every company, ticker and number here is invented.
"""

import json
import random
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from equity_screener import config

OUT = Path(__file__).resolve().parent.parent / "sample_data"
RATES_TO_USD = {"EUR": 1.10, "GBP": 1.30, "CHF": 1.15}

SECTORS = {
    "Energy": [
        ("Aurora Energy", "DEMO:AUR", "EUR"),
        ("Borealis Fuels", "DEMO:BOR", "USD"),
        ("Cinder Power", "DEMO:CIN", "GBp"),
        ("Delta Drilling", "DEMO:DLT", "USD"),
        ("Ember Grid", "DEMO:EMB", "CHF"),
    ],
    "Financials": [
        ("Fjord Bank", "DEMO:FJD", "EUR"),
        ("Granite Insurance", "DEMO:GRN", "USD"),
        ("Harbor Capital", "DEMO:HRB", "GBp"),
        ("Iris Payments", "DEMO:IRS", "USD"),
    ],
    "Real Estate": [
        ("Juniper Estates", "DEMO:JNP", "EUR"),
        ("Keystone REIT", "DEMO:KEY", "USD"),
        ("Lantern Properties", "DEMO:LAN", "CHF"),
        ("Meadow Logistics Parks", "DEMO:MDW", "USD"),
    ],
}
# Deliberately incomplete entries, to show how missing data is highlighted
NO_DATA = {"DEMO:DLT"}
NO_MULTIPLE = {"DEMO:IRS"}

HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_FILL = PatternFill("solid", start_color="1F3A5F", end_color="1F3A5F")


def dcf_workbook(rng: random.Random, currency: str, fair_value: float) -> dict:
    start = rng.uniform(400, 2000)
    end = start * rng.uniform(0.9, 1.7)
    cells = {
        "D256": start, "I256": end,
        "E368": end * 1.03, "I368": end * rng.uniform(1.05, 1.5),
        "E224": -rng.uniform(500, 4000),  # debt is negative in the source model
        "E222": rng.uniform(100, 1500),
    }
    return {
        "properties": {"trading_currency": currency},
        "named_values": {
            "fv_mid": fair_value,
            "_unlevered_fcf_5y_cagr": round(rng.uniform(-8, 18), 2),
        },
        "sheets": {
            config.DCF_SHEET: {"cells": {k: {"value": round(v, 2)} for k, v in cells.items()}}
        },
    }


def style_header(sheet, row: int, titles: dict[int, str]) -> None:
    for column, title in titles.items():
        cell = sheet.cell(row=row, column=column, value=title)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(wrap_text=True, vertical="center")


def add_sector(book: Workbook, name: str, companies: list) -> None:
    sheet = book.create_sheet(name)
    offset = config.SHEET_COLUMN_OFFSET.get(name, 0)
    first, last = config.FIRST_DATA_ROW, config.FIRST_DATA_ROW + len(companies) - 1

    def col(base: int) -> str:
        return get_column_letter(base + offset)

    def span(base: int) -> str:
        return f"${col(base)}${first}:${col(base)}${last}"

    def scaled(base: int, row: int, sign: str = "") -> str:
        """Scale a metric to [-10, 10] relative to its sector."""
        rng = span(base)
        return f"=IFERROR({sign}10*{col(base)}{row}/MAX(ABS(MAX({rng})),ABS(MIN({rng}))),0)"

    multiple = "P/BV" if name in config.SHEETS_USING_PB else "EV/EBITDA"
    # (value column, normalized column, score column, weight, title, lower is better)
    metrics = [
        (9, 10, 11, 0.6, "DCF upside", False),
        (13, 14, 15, 0.4, f"{multiple} upside", False),
        (16, 17, 18, 0.4, "ROIC", False),
        (20, 21, 22, 0.3, "ROIC - WACC", False),
        (23, 24, 25, 0.3, "Operating margin", False),
        (26, 27, 28, 0.4, "EBITDA CAGR past", False),
        (29, 30, 31, 0.2, "EBITDA CAGR next", False),
        (32, 33, 34, 0.4, "FCF CAGR", False),
        (35, 36, 37, 0.25, "Net debt/EBITDA", True),
        (38, 39, 40, 0.25, "FCF conversion", False),
        (41, 42, 43, 0.25, "Interest coverage", False),
        (45, 46, 47, 0.25, "Capex/OCF", True),
    ]
    titles = {2: "COMPANY NAME", 3: "TICKER", 4: "COUNTRY", 5: "SECTOR",
              6 + offset: "STOCK PRICE", 7 + offset: "TOTAL SCORE",
              8 + offset: "DCF fair value", 12 + offset: f"{multiple} fair value",
              19 + offset: "WACC", 44 + offset: "Capex coverage"}
    if offset:
        titles[6] = "INDUSTRY"
    for value, normalized, score, _, title, _ in metrics:
        titles[value + offset] = title
        titles[normalized + offset] = "Normalized"
        titles[score + offset] = "Score"
    style_header(sheet, 4, titles)

    for row, (company, ticker, _) in enumerate(companies, start=first):
        def put(base: int, value) -> None:
            sheet.cell(row=row, column=base + offset, value=value)

        def lookup(index: int) -> str:
            return f"=VLOOKUP($C{row},Database!$C$3:$K$100,{index},FALSE)"

        sheet.cell(row=row, column=2, value=company)
        sheet.cell(row=row, column=3, value=ticker)
        sheet.cell(row=row, column=5, value=name)
        put(6, lookup(3))
        for fair_value, upside in ((8, 9), (12, 13)):
            put(upside, f'=IF(N({col(fair_value)}{row})>0,'
                        f'({col(fair_value)}{row}-{col(6)}{row})/{col(6)}{row},"")')
        put(16, lookup(4))
        put(19, lookup(5))
        put(20, f"={col(16)}{row}-{col(19)}{row}")
        put(23, lookup(6))
        put(38, lookup(9))
        put(41, lookup(7))
        put(44, lookup(8))
        put(45, f'=IFERROR(1/{col(44)}{row},"")')

        for value, normalized, score, weight, _, lower in metrics:
            put(normalized, scaled(value, row, "-" if lower else ""))
            put(score, f"={col(normalized)}{row}*{weight}")

        pillars = [([11, 15], 0.3), ([18, 22, 25], 0.3), ([28, 31, 34], 0.2),
                   ([37, 40, 43, 47], 0.2)]
        put(7, "=" + "+".join(
            "(" + "+".join(f"{col(c)}{row}" for c in columns) + f")*{weight}"
            for columns, weight in pillars))
        for column in range(6 + offset, 48 + offset):
            sheet.cell(row=row, column=column).number_format = "0.00"

    sheet.column_dimensions["B"].width = 26
    sheet.column_dimensions["C"].width = 12
    sheet.freeze_panes = "D5"


def main() -> None:
    rng = random.Random(42)
    OUT.mkdir(exist_ok=True)
    workbooks: dict = {}

    book = Workbook()
    totals = book.active
    totals.title = "TOTAL SCORES"
    style_header(totals, 4, {2: "COMPANY NAME", 3: "TICKER", 4: "SECTOR", 5: "TOTAL SCORE"})
    totals.column_dimensions["B"].width = 26

    database = book.create_sheet("Database")
    style_header(database, 2, dict(enumerate(
        ["Name", "Ticker", "Symbol", "Price (USD)", "ROIC", "WACC", "Operating margin",
         "Interest coverage", "Capex coverage", "FCF / Net income"], start=2)))
    database.column_dimensions["B"].width = 26

    database_row, total_row = 3, 5
    for sector, companies in SECTORS.items():
        for position, (company, ticker, currency) in enumerate(companies):
            price = round(rng.uniform(15, 250), 2)
            values = [company, ticker, ticker.split(":")[1], price,
                      round(rng.uniform(0.02, 0.22), 4), round(rng.uniform(0.07, 0.11), 4),
                      round(rng.uniform(0.05, 0.40), 4), round(rng.uniform(1.5, 25), 2),
                      round(rng.uniform(1.1, 6), 2), round(rng.uniform(0.2, 1.6), 2)]
            for column, value in enumerate(values, start=2):
                database.cell(row=database_row, column=column, value=value)
            database_row += 1

            offset = config.SHEET_COLUMN_OFFSET.get(sector, 0)
            score = f"='{sector}'!{get_column_letter(7 + offset)}{config.FIRST_DATA_ROW + position}"
            for column, value in enumerate([company, ticker, sector, score], start=2):
                totals.cell(row=total_row, column=column, value=value)
            totals.cell(row=total_row, column=5).number_format = "0.00"
            total_row += 1

            if ticker in NO_DATA:
                continue

            def local(usd: float) -> float:
                """Express a USD amount in the trading currency of the company."""
                if currency == "USD":
                    return round(usd, 2)
                if currency == "GBp":
                    return round(usd / RATES_TO_USD["GBP"] * 100, 2)
                return round(usd / RATES_TO_USD[currency], 2)

            multiple_slug = (config.SLUG_PB if sector in config.SHEETS_USING_PB
                             else config.SLUG_EV_EBITDA)
            multiple = "NM" if ticker in NO_MULTIPLE else local(price * rng.uniform(0.7, 1.5))
            workbooks[ticker] = {
                config.SLUG_DCF: dcf_workbook(rng, currency, local(price * rng.uniform(0.6, 1.6))),
                multiple_slug: {
                    "properties": {"trading_currency": currency},
                    "named_values": {"fv_mid": multiple},
                },
            }
        add_sector(book, sector, companies)

    book.save(OUT / "sample_model.xlsx")
    payload = {"note": "Fictional data", "rates_to_usd": RATES_TO_USD, "workbooks": workbooks}
    (OUT / "sample_workbooks.json").write_text(
        json.dumps(payload, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
