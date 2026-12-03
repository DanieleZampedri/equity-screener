"""The processing loop shared by the command line and the graphical interface."""

import logging
import random
import threading
from collections.abc import Callable, Collection
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from openpyxl import load_workbook

from . import config, excel
from .currency import UsdConverter
from .extractor import extract
from .providers import Provider

log = logging.getLogger(__name__)


@dataclass
class Summary:
    processed: int = 0
    failed: int = 0
    interrupted: bool = False


def count_tickers(path: Path, sheets: Optional[Collection[str]] = None) -> dict[str, int]:
    workbook = load_workbook(path)
    return {
        name: len(excel.read_tickers(workbook[name]))
        for name in excel.sector_sheets(workbook)
        if sheets is None or name in sheets
    }


def run(
    path: Path,
    provider: Provider,
    converter: UsdConverter,
    *,
    sheets: Optional[Collection[str]] = None,
    dry_run: bool = False,
    pacing: config.Pacing = config.Pacing(),
    stop: Optional[threading.Event] = None,
    on_ticker: Callable[[str, bool], None] = lambda ticker, ok: None,
) -> Summary:
    """Update the workbook at `path`, saving after every batch."""
    stop = stop or threading.Event()
    workbook = load_workbook(path)
    summary = Summary()

    def pause(bounds: tuple[float, float]) -> None:
        stop.wait(random.uniform(*bounds))  # returns early when stopped

    def save() -> None:
        if not dry_run:
            excel.safe_save(workbook, path)

    for name in excel.sector_sheets(workbook):
        if sheets is not None and name not in sheets:
            continue
        sheet = workbook[name]
        log.info("Sheet: %s", name)

        for index, (row, ticker) in enumerate(excel.read_tickers(sheet), start=1):
            if stop.is_set():
                break
            try:
                result = extract(
                    ticker, name, provider, converter,
                    pause=lambda: pause(pacing.between_requests),
                )
            except Exception:
                log.exception("[%s] unexpected error", ticker)
                result = None

            if not dry_run:
                excel.write_result(sheet, row, result)
            summary.processed += 1
            summary.failed += result is None
            on_ticker(ticker, result is not None)

            pause(pacing.between_tickers)
            if index % pacing.batch_size == 0:
                save()
                pause(pacing.between_batches)

        save()
        if stop.is_set():
            summary.interrupted = True
            break

    return summary
