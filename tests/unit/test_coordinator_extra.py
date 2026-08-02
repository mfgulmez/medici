import pytest
from unittest.mock import MagicMock
from decimal import Decimal
from src.sync.coordinator import SyncCoordinator
from src.core.config import SyncConfig

def test_coordinator_excel_and_text_sync():
    config = SyncConfig(auto_apply_trades=True)
    storage = MagicMock()
    tracker = MagicMock()
    
    storage.get_holdings.return_value = []
    storage.get_cash_balance.return_value = Decimal("0")
    storage.get_trades.return_value = []
    storage.get_pending_trades.return_value = []
    
    coord = SyncCoordinator(config, storage, tracker)
    
    # Test text sync failure (empty text)
    res_err = coord.run_text_sync("invalid random text")
    assert res_err.status == "error"
    
    # Test text sync success
    valid_text = "TTE FONU 1.000 ADET 15,00 TL\nVADESİZ NAKİT BAKİYE 5.000,00 TL"
    res_ok = coord.run_text_sync(valid_text)
    assert res_ok.status == "success"
    assert storage.set_cash_balance.called
    assert tracker.sync_holding.called
    assert storage.save_sync_log.called
    
    # Test excel sync failure (corrupt bytes)
    res_ex_err = coord.run_excel_sync(b"corrupt", "corrupt.xlsx")
    assert res_ex_err.status == "error"
    
    # Test excel sync success
    csv_bytes = (
        "Kurum,Bakiye Turu,Tutar,Fiyat\n"
        "Banka,Vadesiz Nakit Bakiye,2500.00,\n"
        "THYAO,100,250.00,280.00\n"
    ).encode('iso-8859-9')
    res_ex_ok = coord.run_excel_sync(csv_bytes, "statement.csv")
    assert res_ex_ok.status == "success"
