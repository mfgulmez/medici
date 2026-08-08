import logging
from datetime import datetime
from typing import Optional, Any

import pandas as pd

logger = logging.getLogger(__name__)


class ISBankFetcher:
    """
    Fetches BIST stock data, financial ratios (F/K, PD/DD), and statements
    using the isyatirimhisse package.
    """

    def __init__(self) -> None:
        self._cache: dict[str, Any] = {}

    def get_stock_data(
        self, symbol: str, start_date: Optional[str] = None
    ) -> pd.DataFrame | None:
        """
        Fetches daily stock price data for a BIST symbol (e.g., 'THYAO', 'GARAN').
        """
        if not start_date:
            # Default to start of current year
            start_date = f"01-01-{datetime.now().year}"

        symbol_upper = symbol.upper().replace(".IS", "")
        cache_key = f"data_{symbol_upper}_{start_date}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        try:
            from isyatirimhisse import fetch_stock_data

            df = fetch_stock_data(symbols=symbol_upper, start_date=start_date)
            if isinstance(df, pd.DataFrame) and not df.empty:
                self._cache[cache_key] = df
                return df
            else:
                self._cache[cache_key] = None
        except Exception as e:
            logger.debug(
                f"Error fetching stock data via isyatirimhisse for {symbol_upper}: {e}"
            )
            self._cache[cache_key] = None

        return None

    def get_financial_ratios(self, symbols: list[str]) -> pd.DataFrame | None:
        """
        Fetches financial ratios (F/K, PD/DD, etc.) for specified BIST symbols.
        """
        clean_symbols = [s.upper().replace(".IS", "") for s in symbols]
        cache_key = f"ratios_{'_'.join(sorted(clean_symbols))}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        try:
            from isyatirimhisse import fetch_financials

            df = fetch_financials(symbols=clean_symbols)
            if isinstance(df, pd.DataFrame) and not df.empty:
                self._cache[cache_key] = df
                return df
            else:
                self._cache[cache_key] = None
        except Exception as e:
            logger.debug(
                f"Error fetching financial ratios via isyatirimhisse for {clean_symbols}: {e}"
            )
            self._cache[cache_key] = None

        return None
