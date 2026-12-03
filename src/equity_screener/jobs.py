"""Builds everything a run needs."""

import shutil
from dataclasses import dataclass
from pathlib import Path

from . import config
from .currency import UsdConverter, static_converter
from .providers import Provider, SampleProvider

SAMPLE_DIR = Path("sample_data")
DEMO_OUTPUT = Path("output") / "demo_model.xlsx"


@dataclass
class Job:
    workbook: Path
    provider: Provider
    converter: UsdConverter
    pacing: config.Pacing


def demo_job() -> Job:
    """Offline run on a copy of the sample model, so the template never changes."""
    template = SAMPLE_DIR / "sample_model.xlsx"
    if not template.exists():
        raise FileNotFoundError("Run the demo from the repository root.")
    DEMO_OUTPUT.parent.mkdir(exist_ok=True)
    shutil.copyfile(template, DEMO_OUTPUT)
    provider = SampleProvider(SAMPLE_DIR / "sample_workbooks.json")
    return Job(DEMO_OUTPUT, provider, static_converter(provider.rates_to_usd), config.NO_DELAY)
