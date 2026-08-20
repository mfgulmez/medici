from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.data_loader import HistoricalDataLoader
from src.core.models import PricePoint


def test_dataloader_sanitizes_corrupt_cache_on_load(tmp_path):
    """Verify HistoricalDataLoader automatically cleans corrupt cache entries via BadTickFilter on load_data."""
    mock_tefas = MagicMock()
    mock_gold = MagicMock()
    mock_tcmb = MagicMock()

    loader = HistoricalDataLoader(
        mock_tefas, mock_gold, mock_tcmb, cache_dir=str(tmp_path)
    )

    # Injected raw prices with an extreme holiday spike in GLD (1100 -> 0.1175 -> 1105)
    mock_gold.get_gold_history.return_value = [
        PricePoint(date=date(2023, 1, 2), price=Decimal("1100.0")),
        PricePoint(date=date(2023, 1, 3), price=Decimal("0.1175")),
        PricePoint(date=date(2023, 1, 4), price=Decimal("1105.0")),
    ]

    loader.load_data(
        start_date=date(2023, 1, 2),
        end_date=date(2023, 1, 4),
        funds=["GLD"],
    )

    # Verify RAM prices are sanitized
    assert loader.get_price("GLD", date(2023, 1, 2)) == Decimal("1100.0")
    # Bad tick on 2023-01-03 must be forward-filled to 1100.0, NOT 0.1175
    assert loader.get_price("GLD", date(2023, 1, 3)) == Decimal("1100.0")
    assert loader.get_price("GLD", date(2023, 1, 4)) == Decimal("1105.0")

    # Verify anomaly audit trail
    assert len(loader.anomalies_detected) >= 1
    assert loader.anomalies_detected[0].asset_code == "GLD"
    assert loader.anomalies_detected[0].raw_price == Decimal("0.1175")
    assert loader.anomalies_detected[0].imputed_price == Decimal("1100.0")
