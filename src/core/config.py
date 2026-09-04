import json
import os
import typing
from dataclasses import asdict, dataclass, field
from decimal import Decimal
from enum import Enum

from .models import AllocationTarget, AssetType, MarketRegime


def default_regime_targets() -> dict[MarketRegime, list[AllocationTarget]]:
    """[DEPRECATED] Static fallback regime targets.

    Superseded by dynamic ModelPortfolio records (ADR 0021).
    Retained only as fallback for legacy tests and migrations.
    """
    return {
        MarketRegime.BULL: [
            AllocationTarget(
                asset_code="TIV",
                asset_type=AssetType.MONEY_MARKET,
                target_weight=0.15,
                min_weight=0.10,
                max_weight=0.20,
                buy_valor_days=0,
                sell_valor_days=0,
                stopaj_rate=Decimal("0.10"),
            ),
            AllocationTarget(
                asset_code="TTE",
                asset_type=AssetType.EQUITY,
                target_weight=0.25,
                min_weight=0.15,
                max_weight=0.35,
                buy_valor_days=1,
                sell_valor_days=2,
                stopaj_rate=Decimal("0.0"),
            ),
            AllocationTarget(
                asset_code="YAY",
                asset_type=AssetType.FOREIGN_EQUITY,
                target_weight=0.25,
                min_weight=0.15,
                max_weight=0.35,
                buy_valor_days=1,
                sell_valor_days=3,
                stopaj_rate=Decimal("0.10"),
            ),
            AllocationTarget(
                asset_code="TIE",
                asset_type=AssetType.EQUITY,
                target_weight=0.20,
                min_weight=0.10,
                max_weight=0.30,
                buy_valor_days=1,
                sell_valor_days=2,
                stopaj_rate=Decimal("0.0"),
            ),
            AllocationTarget(
                asset_code="IPO_FUND",
                asset_type=AssetType.IPO,
                target_weight=0.15,
                min_weight=0.05,
                max_weight=0.25,
                buy_valor_days=0,
                sell_valor_days=0,
                stopaj_rate=Decimal("0.0"),
            ),
        ],
        MarketRegime.NEUTRAL: [
            AllocationTarget(
                asset_code="TIV",
                asset_type=AssetType.MONEY_MARKET,
                target_weight=0.30,
                min_weight=0.20,
                max_weight=0.40,
                buy_valor_days=0,
                sell_valor_days=0,
                stopaj_rate=Decimal("0.10"),
            ),
            AllocationTarget(
                asset_code="TIE",
                asset_type=AssetType.EQUITY,
                target_weight=0.30,
                min_weight=0.20,
                max_weight=0.40,
                buy_valor_days=1,
                sell_valor_days=2,
                stopaj_rate=Decimal("0.0"),
            ),
            AllocationTarget(
                asset_code="AFA",
                asset_type=AssetType.FOREIGN_EQUITY,
                target_weight=0.20,
                min_weight=0.10,
                max_weight=0.30,
                buy_valor_days=1,
                sell_valor_days=3,
                stopaj_rate=Decimal("0.10"),
            ),
            AllocationTarget(
                asset_code="GLD",
                asset_type=AssetType.GOLD,
                target_weight=0.10,
                min_weight=0.05,
                max_weight=0.15,
                buy_valor_days=0,
                sell_valor_days=0,
                stopaj_rate=Decimal("0.002"),
            ),
            AllocationTarget(
                asset_code="IPO_FUND",
                asset_type=AssetType.IPO,
                target_weight=0.10,
                min_weight=0.0,
                max_weight=0.20,
                buy_valor_days=0,
                sell_valor_days=0,
                stopaj_rate=Decimal("0.0"),
            ),
        ],
        MarketRegime.BEAR: [
            AllocationTarget(
                asset_code="TIV",
                asset_type=AssetType.MONEY_MARKET,
                target_weight=0.50,
                min_weight=0.40,
                max_weight=0.60,
                buy_valor_days=0,
                sell_valor_days=0,
                stopaj_rate=Decimal("0.10"),
            ),
            AllocationTarget(
                asset_code="AYA",
                asset_type=AssetType.EQUITY,
                target_weight=0.15,
                min_weight=0.05,
                max_weight=0.25,
                buy_valor_days=1,
                sell_valor_days=2,
                stopaj_rate=Decimal("0.0"),
            ),
            AllocationTarget(
                asset_code="IPV",
                asset_type=AssetType.FIXED_INCOME,
                target_weight=0.15,
                min_weight=0.05,
                max_weight=0.25,
                buy_valor_days=1,
                sell_valor_days=1,
                stopaj_rate=Decimal("0.10"),
            ),
            AllocationTarget(
                asset_code="GLD",
                asset_type=AssetType.GOLD,
                target_weight=0.15,
                min_weight=0.05,
                max_weight=0.25,
                buy_valor_days=0,
                sell_valor_days=0,
                stopaj_rate=Decimal("0.002"),
            ),
            AllocationTarget(
                asset_code="IPO_FUND",
                asset_type=AssetType.IPO,
                target_weight=0.05,
                min_weight=0.0,
                max_weight=0.10,
                buy_valor_days=0,
                sell_valor_days=0,
                stopaj_rate=Decimal("0.0"),
            ),
        ],
    }


@dataclass
class PortfolioConfig:
    initial_capital: Decimal = Decimal("3200")
    active_regime: MarketRegime = MarketRegime.NEUTRAL
    regime_targets: dict[MarketRegime, list[AllocationTarget]] = field(
        default_factory=dict
    )
    rebalance_drift_threshold: float = 0.07  # 7% drift triggers rebalance

    @property
    def targets(self) -> list[AllocationTarget]:
        """Provides backward compatibility and easy access to active targets"""
        return self.regime_targets.get(
            self.active_regime, self.regime_targets.get(MarketRegime.NEUTRAL, [])
        )


@dataclass
class MarketConfig:
    tefas_rate_limit: int = 6  # requests per minute
    cache_ttl_market: int = 900  # 15 min in seconds
    cache_ttl_fx: int = 300  # 5 min
    evds_api_key: str = field(default_factory=lambda: os.getenv("EVDS_API_KEY", ""))


@dataclass
class SignalConfig:
    dip_buy_atr_multiplier: float = 2.0  # ATR multiplier
    profit_take_atr_multiplier: float = 3.0  # ATR multiplier
    profit_take_ratio: float = 0.25  # sell 25% on profit take
    rsi_oversold: int = 30
    rsi_overbought: int = 70
    sma_short: int = 20
    sma_long: int = 50


@dataclass
class NotificationConfig:
    email_to: str = ""
    email_from: str = ""
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_password: str = ""  # Gmail app password
    daily_report_hour: int = (
        12  # Changed to 12:00 PM for İşCep 13:30 TEFAS cutoff compliance
    )
    daily_report_minute: int = 0


@dataclass
class SyncConfig:
    # Email (IMAP) settings
    imap_host: str = "imap.gmail.com"
    imap_port: int = 993
    imap_username: str = ""
    imap_password: str = ""

    # İşİnternet settings (Phase 2)
    isbank_customer_id: str = ""
    isbank_password: str = ""
    browser_headless: bool = False
    browser_mode: str = "cdp"  # 'cdp' (real Chrome) or 'stealth' (Playwright Chromium)
    chrome_profile_dir: str = ""  # Empty = auto (data/chrome_profile)

    # Sync schedule
    email_sync_interval_minutes: int = 60
    auto_apply_trades: bool = False


@dataclass
class KAPConfig:
    enabled: bool = True
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"
    check_interval_minutes: int = 5
    watched_tickers: list[str] = field(default_factory=list)
    min_impact_score: float = 0.60


@dataclass
class AppConfig:
    portfolio: PortfolioConfig = field(default_factory=PortfolioConfig)
    market: MarketConfig = field(default_factory=MarketConfig)
    signals: SignalConfig = field(default_factory=SignalConfig)
    notifications: NotificationConfig = field(default_factory=NotificationConfig)
    sync: SyncConfig = field(default_factory=SyncConfig)
    kap: KAPConfig = field(default_factory=KAPConfig)
    db_path: str = "data/medici.db"
    dashboard_host: str = "127.0.0.1"
    dashboard_port: int = 8000


class ConfigEncoder(json.JSONEncoder):
    def default(self, obj: typing.Any) -> typing.Any:
        if isinstance(obj, Decimal):
            return str(obj)
        if isinstance(obj, Enum):
            return obj.value
        return super().default(obj)

    def encode(self, obj: typing.Any) -> str:
        def _convert_enum_keys(o: typing.Any) -> typing.Any:
            if isinstance(o, Enum):
                return o.value
            elif isinstance(o, dict):
                return {
                    k.value
                    if isinstance(k, Enum)
                    else str(k)
                    if not isinstance(k, (str, int, float, bool, type(None)))
                    else k: _convert_enum_keys(v)
                    for k, v in o.items()
                }
            elif isinstance(o, list):
                return [_convert_enum_keys(v) for v in o]
            elif hasattr(o, "__dataclass_fields__"):
                return _convert_enum_keys(asdict(o))
            return o

        return super().encode(_convert_enum_keys(obj))


def _decode_config(dct: typing.Any) -> typing.Any:
    if "initial_capital" in dct:
        dct["initial_capital"] = Decimal(str(dct["initial_capital"]))

    if "active_regime" in dct:
        dct["active_regime"] = MarketRegime(dct["active_regime"])

    if "regime_targets" in dct:
        regime_targets = {}
        for regime_str, target_list in dct["regime_targets"].items():
            regime = MarketRegime(regime_str)
            targets = []
            for t in target_list:
                if isinstance(t, dict):
                    t["asset_type"] = AssetType(t["asset_type"])
                    targets.append(AllocationTarget(**t))
                else:
                    targets.append(t)
            regime_targets[regime] = targets
        dct["regime_targets"] = regime_targets

    # Migrate legacy config
    if "targets" in dct and "regime_targets" not in dct:
        targets = []
        for t in dct["targets"]:
            if isinstance(t, dict):
                t["asset_type"] = AssetType(t["asset_type"])
                targets.append(AllocationTarget(**t))
            else:
                targets.append(t)

        # We need to import the default ones to not lose other regimes, but this is a simple migration
        dct["regime_targets"] = {MarketRegime.NEUTRAL: targets}
        dct["active_regime"] = MarketRegime.NEUTRAL

    return dct


def load_config(path: str) -> AppConfig:
    """Loads configuration from a JSON file, returns defaults if it doesn't exist."""
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass

    if not os.path.exists(path):
        config = AppConfig()
    else:
        try:
            with open(path) as f:
                data = json.load(f, object_hook=_decode_config)

            portfolio = (
                PortfolioConfig(**data.get("portfolio", {}))
                if "portfolio" in data
                else PortfolioConfig()
            )
            market = (
                MarketConfig(**data.get("market", {}))
                if "market" in data
                else MarketConfig()
            )
            signals = (
                SignalConfig(**data.get("signals", {}))
                if "signals" in data
                else SignalConfig()
            )
            notifications = (
                NotificationConfig(**data.get("notifications", {}))
                if "notifications" in data
                else NotificationConfig()
            )
            sync = (
                SyncConfig(**data.get("sync", {})) if "sync" in data else SyncConfig()
            )
            kap = KAPConfig(**data.get("kap", {})) if "kap" in data else KAPConfig()

            config = AppConfig(
                portfolio=portfolio,
                market=market,
                signals=signals,
                notifications=notifications,
                sync=sync,
                kap=kap,
                db_path=data.get("db_path", "data/medici.db"),
                dashboard_host=data.get("dashboard_host", "127.0.0.1"),
                dashboard_port=data.get("dashboard_port", 8000),
            )
        except Exception as e:
            import logging

            logging.getLogger(__name__).error(
                "Failed to parse configuration file %s: %s. Reverting to default configuration.",
                path,
                e,
                exc_info=True,
            )
            config = AppConfig()

    if os.environ.get("SMTP_PASSWORD"):
        config.notifications.smtp_password = os.environ["SMTP_PASSWORD"]
    if os.environ.get("IMAP_PASSWORD"):
        config.sync.imap_password = os.environ["IMAP_PASSWORD"]
    if os.environ.get("ISBANK_CUSTOMER_ID"):
        config.sync.isbank_customer_id = os.environ["ISBANK_CUSTOMER_ID"]
    if os.environ.get("ISBANK_PASSWORD"):
        config.sync.isbank_password = os.environ["ISBANK_PASSWORD"]
    if os.environ.get("GEMINI_API_KEY"):
        config.kap.gemini_api_key = os.environ["GEMINI_API_KEY"]
    if os.environ.get("DASHBOARD_HOST"):
        config.dashboard_host = os.environ["DASHBOARD_HOST"]

    # Warn about missing secrets — .env is the authoritative source
    import logging

    _log = logging.getLogger(__name__)
    _secret_checks = {
        "GEMINI_API_KEY": config.kap.gemini_api_key,
        "SMTP_PASSWORD": config.notifications.smtp_password,
        "IMAP_PASSWORD": config.sync.imap_password,
        "ISBANK_CUSTOMER_ID": config.sync.isbank_customer_id,
        "ISBANK_PASSWORD": config.sync.isbank_password,
    }
    _missing = [k for k, v in _secret_checks.items() if not v]
    if _missing:
        _log.warning(
            "Missing secrets (set in .env file): %s — "
            "related features will be disabled.",
            ", ".join(_missing),
        )

    return config


def save_config(config: AppConfig, path: str) -> None:
    """Saves the configuration to a JSON file."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    # Pre-process enum keys before passing to json.dump
    def _convert_keys(obj: typing.Any) -> typing.Any:
        if isinstance(obj, dict):
            new_dict = {}
            for k, v in obj.items():
                if isinstance(k, MarketRegime) or isinstance(k, AssetType):
                    k = k.value
                new_dict[k] = _convert_keys(v)
            return new_dict
        elif isinstance(obj, list):
            return [_convert_keys(v) for v in obj]
        return obj

    config_dict = _convert_keys(asdict(config))

    # Security: Prevent secrets loaded from environment variables
    # from being persisted back to the unencrypted JSON file.
    if "notifications" in config_dict:
        config_dict["notifications"]["smtp_password"] = ""
    if "sync" in config_dict:
        config_dict["sync"]["imap_password"] = ""
        config_dict["sync"]["isbank_customer_id"] = ""
        config_dict["sync"]["isbank_password"] = ""
    if "kap" in config_dict:
        config_dict["kap"]["gemini_api_key"] = ""

    with open(path, "w") as f:
        json.dump(config_dict, f, cls=ConfigEncoder, indent=4)
