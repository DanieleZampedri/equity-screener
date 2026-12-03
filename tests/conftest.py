import shutil
from pathlib import Path

import pytest

from equity_screener.currency import static_converter
from equity_screener.providers import SampleProvider

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def provider():
    return SampleProvider(ROOT / "sample_data" / "sample_workbooks.json")


@pytest.fixture
def converter(provider):
    return static_converter(provider.rates_to_usd)


@pytest.fixture
def model(tmp_path):
    target = tmp_path / "model.xlsx"
    shutil.copyfile(ROOT / "sample_data" / "sample_model.xlsx", target)
    return target
