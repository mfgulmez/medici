from decimal import Decimal
from unittest.mock import MagicMock, patch

from src.sync.browser_sync import (
    BrowserStatementScraper,
    _find_chrome_path,
    _human_delay,
)


def test_find_chrome_path():
    path = _find_chrome_path()
    assert path is None or isinstance(path, str)


def test_human_delay():
    with patch("time.sleep") as mock_sleep:
        _human_delay(0.1, 0.2)
        mock_sleep.assert_called_once()


def test_browser_scraper_init():
    scraper = BrowserStatementScraper(
        customer_id="cust123", password="pass", headless=True, browser_mode="stealth"
    )
    assert scraper.customer_id == "cust123"
    assert scraper.password == "pass"
    assert scraper.headless is True
    assert scraper.browser_mode == "stealth"


def test_extract_all_text():
    scraper = BrowserStatementScraper()
    mock_page = MagicMock()
    mock_page.evaluate.return_value = "Page content"
    mock_frame = MagicMock()
    mock_frame.evaluate.return_value = "Frame content"
    mock_page.frames = [mock_frame]

    mock_context = MagicMock()
    mock_context.pages = [mock_page]

    text = scraper._extract_all_text(mock_context)
    assert "Page content" in text
    assert "Frame content" in text


def test_dump_raw_text(tmp_path):
    scraper = BrowserStatementScraper()
    mock_context = MagicMock()
    mock_page = MagicMock()
    mock_page.evaluate.return_value = "Dumpable content"
    mock_page.frames = []
    mock_context.pages = [mock_page]

    status_fn = MagicMock()
    scraper._dump_raw_text(mock_context, status_fn, label="test")
    status_fn.assert_called()


def test_scrape_portfolio_error_handling():
    scraper = BrowserStatementScraper(customer_id="123", password="abc")
    status_updates = []

    def callback(msg: str):
        status_updates.append(msg)

    with (
        patch.object(scraper, "_launch_chrome_cdp", side_effect=Exception("CDP Fail")),
        patch.object(scraper, "_launch_stealth", side_effect=Exception("Stealth Fail")),
    ):
        with patch("playwright.sync_api.sync_playwright") as mock_pw:
            mock_pw_inst = MagicMock()
            mock_pw.return_value.__enter__.return_value = mock_pw_inst

            result = scraper.scrape_portfolio(status_callback=callback)
            assert result is not None
            assert len(result.holdings) == 0
            assert result.cash_balance == Decimal("0")
