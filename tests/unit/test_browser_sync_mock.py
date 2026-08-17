"""Unit tests for browser_sync.py credential filtering, path discovery, and parsing methods."""

import logging
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.sync.browser_sync import (
    BrowserStatementScraper,
    _CredentialFilter,
    _find_chrome_path,
    _human_delay,
)


@pytest.mark.unit
def test_credential_filter_redacts_sensitive_fields():
    """Verify logger filter redacts sensitive credential strings."""
    filt = _CredentialFilter()

    # Sensitive record
    rec_sensitive = logging.LogRecord(
        "test",
        logging.INFO,
        "path",
        10,
        "Attempting login with password: secret123",
        (),
        None,
    )
    assert filt.filter(rec_sensitive) is True
    assert "REDACTED" in rec_sensitive.msg
    assert "secret123" not in rec_sensitive.msg

    # Safe record
    rec_safe = logging.LogRecord(
        "test", logging.INFO, "path", 10, "Navigating to login page", (), None
    )
    assert filt.filter(rec_safe) is True
    assert "Navigating to login page" in rec_safe.msg


@pytest.mark.unit
def test_parse_turkish_number_helper():
    """Verify scraper Turkish number parsing handles formatted currency strings."""
    scraper = BrowserStatementScraper()
    assert scraper._parse_turkish_number("1.250,50") == Decimal("1250.50")
    assert scraper._parse_turkish_number("100,00 TL") == Decimal("100.00")
    assert scraper._parse_turkish_number("0,00") == Decimal("0.00")


@pytest.mark.unit
def test_human_delay_executes_without_error():
    """Verify human delay helper executes with valid bounds."""
    _human_delay(min_s=0.01, max_s=0.02)


@pytest.mark.unit
def test_find_chrome_path_returns_string_or_none():
    """Verify chrome executable finder executes safely."""
    path = _find_chrome_path()
    assert path is None or isinstance(path, str)


@pytest.mark.unit
def test_extract_all_text_with_mock_context():
    """Verify DOM text extractor iterates across pages and frames safely."""
    scraper = BrowserStatementScraper()

    mock_frame = MagicMock()
    mock_frame.evaluate.return_value = "İş Bankası Vadesiz Hesap Bakiyesi: 10.000 TL"

    mock_page = MagicMock()
    mock_page.evaluate.return_value = "İş Bankası İnternet Şubesi Portföy Sayfası"
    mock_page.frames = [mock_frame]

    mock_context = MagicMock()
    mock_context.pages = [mock_page]

    extracted = scraper._extract_all_text(mock_context)
    assert "Portföy Sayfası" in extracted
    assert "Vadesiz Hesap" in extracted
