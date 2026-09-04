import json
import os
from decimal import Decimal
from unittest.mock import patch

from src.core.config import (
    AppConfig,
    ConfigEncoder,
    PortfolioConfig,
    _decode_config,
    default_regime_targets,
    load_config,
    save_config,
)
from src.core.models import AssetType, MarketRegime


def test_default_regime_targets_and_portfolio_config():
    targets_map = default_regime_targets()
    assert MarketRegime.BULL in targets_map
    assert MarketRegime.NEUTRAL in targets_map
    assert MarketRegime.BEAR in targets_map

    # Default PortfolioConfig has empty regime_targets (ADR 0021 zero-state)
    p_config_empty = PortfolioConfig()
    assert p_config_empty.targets == []

    # Explicit regime_targets provided
    p_config = PortfolioConfig(
        active_regime=MarketRegime.BULL, regime_targets=targets_map
    )
    assert len(p_config.targets) == len(targets_map[MarketRegime.BULL])

    # Test fallback when regime is not in map
    p_config.regime_targets = {}
    assert p_config.targets == []



def test_config_encoder():
    data = {
        "dec": Decimal("123.45"),
        "enum_asset": AssetType.EQUITY,
        "enum_regime": MarketRegime.BULL,
        "nested_dict": {MarketRegime.BEAR: [1, 2]},
    }
    encoded = json.dumps(data, cls=ConfigEncoder)
    assert "123.45" in encoded
    assert "EQUITY" in encoded
    assert "BULL" in encoded


def test_decode_config_legacy_migration():
    legacy_data = {
        "initial_capital": "5000",
        "active_regime": "BULL",
        "targets": [
            {
                "asset_code": "TIV",
                "asset_type": "MONEY_MARKET",
                "target_weight": 0.5,
                "min_weight": 0.4,
                "max_weight": 0.6,
                "buy_valor_days": 0,
                "sell_valor_days": 0,
                "stopaj_rate": 0.1,
            }
        ],
    }
    decoded = _decode_config(legacy_data)
    assert decoded["initial_capital"] == Decimal("5000")
    assert (
        decoded["active_regime"] == MarketRegime.NEUTRAL
    )  # legacy migration forces NEUTRAL
    assert MarketRegime.NEUTRAL in decoded["regime_targets"]
    assert len(decoded["regime_targets"][MarketRegime.NEUTRAL]) == 1
    assert decoded["regime_targets"][MarketRegime.NEUTRAL][0].asset_code == "TIV"


def test_decode_config_modern_regime_targets():
    modern_data = {
        "initial_capital": "10000",
        "active_regime": "BEAR",
        "regime_targets": {
            "BEAR": [
                {
                    "asset_code": "GLD",
                    "asset_type": "GOLD",
                    "target_weight": 1.0,
                    "min_weight": 0.9,
                    "max_weight": 1.0,
                    "buy_valor_days": 0,
                    "sell_valor_days": 0,
                    "stopaj_rate": 0.0,
                }
            ]
        },
    }
    decoded = _decode_config(modern_data)
    assert decoded["initial_capital"] == Decimal("10000")
    assert decoded["active_regime"] == MarketRegime.BEAR
    assert MarketRegime.BEAR in decoded["regime_targets"]
    assert decoded["regime_targets"][MarketRegime.BEAR][0].asset_code == "GLD"


def test_save_and_load_config(tmp_path):
    cfg_file = str(tmp_path / "test_config.json")

    # Test loading from non-existent file gives default config
    cfg_default = load_config(cfg_file)
    assert cfg_default.portfolio.initial_capital == Decimal("3200")

    # Modify and save
    cfg_default.portfolio.initial_capital = Decimal("9999")
    cfg_default.portfolio.active_regime = MarketRegime.BEAR
    cfg_default.dashboard_port = 9000
    save_config(cfg_default, cfg_file)

    assert os.path.exists(cfg_file)

    # Load saved config
    cfg_loaded = load_config(cfg_file)
    assert cfg_loaded.portfolio.initial_capital == Decimal("9999")
    assert cfg_loaded.portfolio.active_regime == MarketRegime.BEAR
    assert cfg_loaded.dashboard_port == 9000


def test_load_config_invalid_json(tmp_path):
    cfg_file = str(tmp_path / "bad_config.json")
    with open(cfg_file, "w") as f:
        f.write("{ invalid json [")

    with patch("logging.Logger.error") as mock_log_error:
        cfg = load_config(cfg_file)
        assert cfg.portfolio.initial_capital == Decimal("3200")
        mock_log_error.assert_called_once()


def test_load_config_env_vars(tmp_path):
    cfg_file = str(tmp_path / "env_config.json")
    cfg_default = AppConfig()
    save_config(cfg_default, cfg_file)

    env_mock = {
        "SMTP_PASSWORD": "secret_smtp",
        "IMAP_PASSWORD": "secret_imap",
        "ISBANK_CUSTOMER_ID": "12345678",
        "ISBANK_PASSWORD": "secret_isbank",
        "GEMINI_API_KEY": "secret_gemini",
    }
    with patch.dict(os.environ, env_mock, clear=False):
        cfg = load_config(cfg_file)
        assert cfg.notifications.smtp_password == "secret_smtp"
        assert cfg.sync.imap_password == "secret_imap"
        assert cfg.sync.isbank_customer_id == "12345678"
        assert cfg.sync.isbank_password == "secret_isbank"
        assert cfg.kap.gemini_api_key == "secret_gemini"


def test_load_config_missing_secrets_warning(tmp_path):
    cfg_file = str(tmp_path / "empty_secrets.json")
    cfg = AppConfig()
    save_config(cfg, cfg_file)

    with (
        patch("dotenv.load_dotenv"),
        patch.dict(os.environ, {}, clear=True),
        patch("logging.Logger.warning") as mock_warn,
    ):
        loaded_cfg = load_config(cfg_file)
        assert loaded_cfg is not None
        mock_warn.assert_called_once()
        warning_msg = mock_warn.call_args[0][1]
        assert "ISBANK_CUSTOMER_ID" in warning_msg
        assert "ISBANK_PASSWORD" in warning_msg
