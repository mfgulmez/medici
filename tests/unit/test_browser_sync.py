import pytest
from decimal import Decimal
from src.sync.browser_sync import BrowserStatementScraper


def test_browser_statement_scraper_init():
    scraper = BrowserStatementScraper(
        customer_id="12345678", password="secretpassword", headless=True
    )
    assert scraper.customer_id == "12345678"
    assert scraper.password == "secretpassword"
    assert scraper.headless is True


def test_browser_number_parser():
    scraper = BrowserStatementScraper()
    assert scraper._parse_turkish_number("1.418") == Decimal("1418")
    assert scraper._parse_turkish_number("51,391921") == Decimal("51.391921")
    assert scraper._parse_turkish_number("437.70 TL") == Decimal("437.70")
