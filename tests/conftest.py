import socket
from datetime import datetime
from decimal import Decimal

import pytest

from src.core.models import (
    AssetType,
    Holding,
    KAPDisclosure,
    PortfolioSnapshot,
    PriceSnapshot,
    Signal,
    SignalType,
    Trade,
    TradeAction,
)
from src.signals.models import SignalContext

_orig_socket_connect = socket.socket.connect


def _guarded_socket_connect(self, address):
    host = address[0] if isinstance(address, (tuple, list)) else address
    host_str = str(host)
    if host in (
        "127.0.0.1",
        "localhost",
        "::1",
        "0.0.0.0",
        None,
    ) or host_str.startswith("127."):
        return _orig_socket_connect(self, address)
    raise RuntimeError(
        f"External network connection to {address} is blocked during tests. "
        f"Ensure all network adapters and HTTP clients are properly mocked."
    )


@pytest.fixture(autouse=True, scope="session")
def block_external_sockets():
    """Autouse fixture ensuring unit tests never make live outbound network requests."""
    socket.socket.connect = _guarded_socket_connect
    yield
    socket.socket.connect = _orig_socket_connect


@pytest.fixture
def sample_trade():
    """Provides a sample equity buy Trade."""
    return Trade(
        id="trade-1",
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        action=TradeAction.BUY,
        quantity=Decimal("100"),
        price=Decimal("10.50"),
        date=datetime(2026, 1, 1, 10, 0, 0),
        notes="Sample test trade",
    )


@pytest.fixture
def sample_holding():
    """Provides a sample Holding object."""
    return Holding(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        quantity=Decimal("100"),
        cost_basis=Decimal("10.50"),
        purchase_date=datetime(2026, 1, 1),
    )


@pytest.fixture
def sample_price_snapshot():
    """Provides a sample PriceSnapshot."""
    return PriceSnapshot(
        asset_code="TIE", price=Decimal("11.00"), timestamp=datetime(2026, 1, 2)
    )


@pytest.fixture
def sample_signal():
    """Provides a sample tactical buy Signal."""
    return Signal(
        id="sig-1",
        signal_type=SignalType.DIP_BUY,
        asset_code="TIE",
        action=TradeAction.BUY,
        confidence=80,
        message="Tactical dip buy opportunity detected",
        created_at=datetime(2026, 1, 1),
        is_active=True,
    )


@pytest.fixture
def sample_signal_context():
    """Provides a sample SignalContext for signal rule evaluations."""
    return SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("10.00"),
        cost_basis=Decimal("12.00"),
        price_history=[
            Decimal("12.50"),
            Decimal("11.50"),
            Decimal("10.50"),
            Decimal("10.00"),
        ],
        policy_rate=Decimal("0.5"),
        inflation_rate=0.3,
    )


@pytest.fixture
def sample_portfolio_snapshot():
    """Provides a sample PortfolioSnapshot."""
    return PortfolioSnapshot(
        timestamp=datetime(2026, 1, 1),
        total_value=Decimal("10000.00"),
        holdings={"TIE": Decimal("100")},
        allocation={"EQUITY": 1.0},
        daily_pnl=Decimal("150.00"),
    )


@pytest.fixture
def sample_kap_disclosure():
    """Provides a sample KAPDisclosure object."""
    return KAPDisclosure(
        id="kap-1",
        disclosure_index=123456,
        stock_code="TIE",
        company_name="TIE A.S.",
        subject="Ozel Durum Aciklamasi",
        summary="Yeni is iliskisi ve sozlesme imzalanmasi",
        publish_date=datetime(2026, 1, 1, 14, 30),
        disclosure_class="Ozel",
        event_type="Ozel Durum",
        sentiment="BULLISH",
        impact_score=0.85,
        summary_tr="Olumlu is iliskisi duyurusu",
        urgency="MEDIUM",
        is_processed=False,
    )
