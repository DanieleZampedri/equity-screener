# Equity Screener

A Python tool that fills an Excel equity screening model: for each ticker it reads valuation data, derives a set of metrics and writes them to the spreadsheet, which scores every company against its sector.

It runs **fully offline** on a dataset of fictional companies.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

equity-screener          # command line
equity-screener-gui      # desktop interface
```

Run the commands from the repository root. The program works on a copy of the sample model and saves it to `output/demo_model.xlsx`; open it in Excel or LibreOffice to see the scores. One company deliberately has no data and one has a missing multiple, to show how gaps are highlighted.

The GUI needs Python with Tkinter.

![Desktop interface after a run](docs/gui.png)

## Features

- One processing pipeline shared by the CLI and the multithreaded Tkinter GUI
- Data sources behind a small interface, easy to replace
- Currency conversion to USD, including minor units such as pence (`GBp`)
- Intermediate saves through a temporary file, so a failed write keeps the original
- Missing values highlighted in the spreadsheet
- Tests and continuous integration

## Architecture

```mermaid
flowchart LR
    CLI[cli.py] --> P[pipeline.py]
    GUI[gui.py] --> P
    P --> E[extractor.py]
    E --> PR{{Provider}}
    PR --> S[SampleProvider<br/>local JSON]
    E --> M[metrics.py]
    E --> C[currency.py]
    P --> X[excel.py]
    X --> F[(Excel model)]
```

| Module | Responsibility |
|---|---|
| `pipeline.py` | Loop over sheets and tickers, batching, saving, cancellation |
| `extractor.py` | Turn raw workbooks into the metrics of one ticker |
| `providers.py` | Data access |
| `metrics.py` | Pure functions: parsing, CAGR, net debt / EBITDA |
| `currency.py` | Conversion to USD |
| `excel.py` | Reading tickers, writing results, safe saving |
| `jobs.py` | Setup of a run |
| `config.py` | Workbook layout, data identifiers, timing |

### Design choices

- **Providers** expose a single `fetch(ticker, slug)` method, so the rest of the code does not know where the data comes from.
- **The GUI never touches widgets from the worker thread**: results travel through a `queue.Queue`, and a `threading.Event` cancels the run.
- **A failed conversion yields a missing value**, never a number in the wrong currency.

## Scoring model

| Pillar | Weight | Metrics |
|---|---|---|
| Valuation | 30% | DCF upside, EV/EBITDA or P/BV upside |
| Profitability | 30% | ROIC, ROIC minus WACC, operating margin |
| Growth | 20% | EBITDA CAGR (past and expected), free cash flow CAGR |
| Financial resilience | 20% | Net debt/EBITDA, FCF conversion, interest coverage, capex/OCF |

Each metric is scaled to the range -10 to 10 within its sector. This is a simplified normalization.

## Development

```bash
pytest
ruff check .
python scripts/make_sample_data.py   # regenerate the sample data
```

## Disclaimer

Personal project. All companies and figures are fictional, and nothing here is financial advice.

## License

[MIT](LICENSE)
