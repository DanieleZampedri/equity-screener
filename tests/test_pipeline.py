import threading

from openpyxl import load_workbook

from equity_screener import config, excel, pipeline


def run(model, provider, converter, **kwargs):
    return pipeline.run(model, provider, converter, pacing=config.NO_DELAY, **kwargs)


def test_fills_every_sector(model, provider, converter):
    summary = run(model, provider, converter)
    assert (summary.processed, summary.failed) == (13, 1)

    book = load_workbook(model)
    assert book["Energy"]["H5"].value > 0
    assert book["Real Estate"]["I5"].value > 0  # shifted by one column


def test_missing_data_is_highlighted(model, provider, converter):
    run(model, provider, converter, sheets=["Energy"])
    cell = load_workbook(model)["Energy"]["H8"]  # DEMO:DLT has no data
    assert cell.value == 0
    assert cell.fill.start_color.rgb == excel.FILL_MISSING.start_color.rgb


def test_dry_run_leaves_the_file_untouched(model, provider, converter):
    before = model.read_bytes()
    run(model, provider, converter, dry_run=True)
    assert model.read_bytes() == before


def test_stop_interrupts(model, provider, converter):
    stop = threading.Event()
    summary = run(model, provider, converter, stop=stop, on_ticker=lambda *_: stop.set())
    assert summary.interrupted
    assert summary.processed == 1
