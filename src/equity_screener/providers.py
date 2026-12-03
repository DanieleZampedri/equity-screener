"""Data sources. A provider returns the raw valuation workbook of a ticker."""

import json
import logging
from pathlib import Path
from typing import Optional, Protocol

log = logging.getLogger(__name__)


class Provider(Protocol):
    def fetch(self, ticker: str, slug: str) -> Optional[dict]: ...


class SampleProvider:
    """Reads fictional workbooks from a JSON file. Needs no network."""

    def __init__(self, path: Path) -> None:
        self._data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.rates_to_usd: dict[str, float] = self._data["rates_to_usd"]

    def fetch(self, ticker: str, slug: str) -> Optional[dict]:
        workbook = self._data["workbooks"].get(ticker, {}).get(slug)
        if workbook is None:
            log.warning("[%s] no data for %s", ticker, slug)
        return workbook
