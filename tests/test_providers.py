from equity_screener import config


def test_returns_known_workbook(provider):
    workbook = provider.fetch("DEMO:AUR", config.SLUG_DCF)
    assert config.DCF_SHEET in workbook["sheets"]


def test_unknown_ticker(provider):
    assert provider.fetch("DEMO:NOPE", config.SLUG_DCF) is None
