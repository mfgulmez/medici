from datetime import datetime
from decimal import Decimal

import pytest

from src.core.models import AssetType, Holding, Trade, TradeAction
from src.sync.email_parser import EmailStatementParser
from src.sync.models import ParsedHolding, ParsedPortfolio, ParsedTrade
from src.sync.reconciler import Reconciler


def test_parse_turkish_number():
    parser = EmailStatementParser("localhost", 993, "test", "pass")
    assert parser._parse_turkish_number("1.234,56") == Decimal("1234.56")
    assert parser._parse_turkish_number("123,4567") == Decimal("123.4567")
    assert parser._parse_turkish_number(" 20.0000 ") == Decimal("20")
    assert parser._parse_turkish_number("1052.00") == Decimal("1052.00")
    assert parser._parse_turkish_number("0,02") == Decimal("0.02")
    assert parser._parse_turkish_number("") == Decimal("0")


def test_reconcile_holdings():
    reconciler = Reconciler(
        qty_tolerance=Decimal("0.001"), cost_tolerance=Decimal("0.01")
    )

    parsed_holdings = [
        ParsedHolding(
            asset_code="TIV",
            asset_type=AssetType.MONEY_MARKET,
            quantity=Decimal("1000.00"),
            cost_basis=Decimal("1.2345"),
            current_nav=Decimal("1.25"),
        ),
        ParsedHolding(
            asset_code="TTE",
            asset_type=AssetType.EQUITY,
            quantity=Decimal("500.00"),
            cost_basis=Decimal("2.3456"),
            current_nav=Decimal("2.40"),
        ),
        ParsedHolding(
            asset_code="YAY",
            asset_type=AssetType.FOREIGN_EQUITY,
            quantity=Decimal("200.00"),
            cost_basis=Decimal("3.4567"),
            current_nav=Decimal("3.50"),
        ),
    ]

    local_holdings = [
        Holding(
            asset_code="TIV",
            asset_type=AssetType.MONEY_MARKET,
            quantity=Decimal("1000.00"),
            cost_basis=Decimal("1.2345"),
            purchase_date=datetime.now().date(),
        ),
        Holding(
            asset_code="TTE",
            asset_type=AssetType.EQUITY,
            quantity=Decimal("495.00"),
            cost_basis=Decimal("2.3456"),
            purchase_date=datetime.now().date(),
        ),  # Qty mismatch
        Holding(
            asset_code="AFA",
            asset_type=AssetType.FOREIGN_EQUITY,
            quantity=Decimal("100.00"),
            cost_basis=Decimal("4.5678"),
            purchase_date=datetime.now().date(),
        ),  # Closed holding
    ]

    report = reconciler.reconcile(
        parsed_holdings=parsed_holdings,
        local_holdings=local_holdings,
        parsed_cash=Decimal("5000.00"),
        local_cash=Decimal("4850.50"),
        parsed_trades=[],
        local_trades=[],
    )

    # Assertions
    # New holdings (YAY in parsed but not local)
    assert len(report.new_holdings) == 1
    assert report.new_holdings[0].asset_code == "YAY"

    # Closed holdings (AFA in local but not parsed)
    assert len(report.closed_holdings) == 1
    assert report.closed_holdings[0] == "AFA"

    # Quantity differences (TTE has difference of +5 parsed vs local)
    assert len(report.quantity_diffs) == 1
    assert report.quantity_diffs[0]["asset_code"] == "TTE"
    assert report.quantity_diffs[0]["diff"] == Decimal("5.00")

    # Cash difference
    assert report.cash_diff == Decimal("149.50")


def test_reconcile_trades():
    reconciler = Reconciler()

    parsed_date = datetime(2026, 7, 22, 10, 30, 0)
    local_date = datetime(2026, 7, 22, 10, 31, 0)

    parsed_trades = [
        # Match
        ParsedTrade(
            asset_code="TIV",
            asset_type=AssetType.MONEY_MARKET,
            action=TradeAction.BUY,
            quantity=Decimal("100.00"),
            price=Decimal("1.23"),
            date=parsed_date,
        ),
        # Unmatched action
        ParsedTrade(
            asset_code="TTE",
            asset_type=AssetType.EQUITY,
            action=TradeAction.SELL,
            quantity=Decimal("50.00"),
            price=Decimal("2.34"),
            date=parsed_date,
        ),
        # Unmatched date
        ParsedTrade(
            asset_code="AFA",
            asset_type=AssetType.FOREIGN_EQUITY,
            action=TradeAction.BUY,
            quantity=Decimal("30.00"),
            price=Decimal("3.45"),
            date=parsed_date,
        ),
    ]

    local_trades = [
        Trade(
            asset_code="TIV",
            asset_type=AssetType.MONEY_MARKET,
            action=TradeAction.BUY,
            quantity=Decimal("100.00"),
            price=Decimal("1.23"),
            date=local_date,
        ),
        Trade(
            asset_code="TTE",
            asset_type=AssetType.EQUITY,
            action=TradeAction.BUY,
            quantity=Decimal("50.00"),
            price=Decimal("2.34"),
            date=local_date,
        ),
        Trade(
            asset_code="AFA",
            asset_type=AssetType.FOREIGN_EQUITY,
            action=TradeAction.BUY,
            quantity=Decimal("30.00"),
            price=Decimal("3.45"),
            date=datetime(2026, 7, 20, 10, 30, 0),
        ),  # Date too far
    ]

    report = reconciler.reconcile(
        parsed_holdings=[],
        local_holdings=[],
        parsed_cash=Decimal("0"),
        local_cash=Decimal("0"),
        parsed_trades=parsed_trades,
        local_trades=local_trades,
    )

    assert len(report.unmatched_trades) == 2
    unmatched_codes = [t.asset_code for t in report.unmatched_trades]
    assert "TTE" in unmatched_codes
    assert "AFA" in unmatched_codes


def test_parse_xml_trade_confirmation():
    parser = EmailStatementParser("localhost", 993, "test", "pass")

    xml_data = """<CreditNote xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2" xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" xmlns="urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2">
    <cbc:ID>A022026793314733</cbc:ID>
    <cbc:IssueDate>2026-07-21</cbc:IssueDate>
    <cbc:IssueTime>17:43:18</cbc:IssueTime>
    <cbc:Note>Yatırım Fonu Alım Talimatı</cbc:Note>
    <cac:LegalMonetaryTotal>
        <cbc:PayableAmount currencyID="TRY">1052.00</cbc:PayableAmount>
    </cac:LegalMonetaryTotal>
    <cac:CreditNoteLine>
        <cbc:ID>1</cbc:ID>
        <cac:Item>
            <cbc:Description>0,740625</cbc:Description>
            <cbc:Name>Bugünkü Fiyat.</cbc:Name>
        </cac:Item>
    </cac:CreditNoteLine>
    <cac:CreditNoteLine>
        <cbc:ID>43</cbc:ID>
        <cac:Item>
            <cbc:Description>809000-TIE</cbc:Description>
            <cbc:Name>Kıymet Kodu-Adı</cbc:Name>
        </cac:Item>
    </cac:CreditNoteLine>
    </CreditNote>"""

    trades = parser.parse_xml_trade_confirmation(xml_data.encode("utf-8"))
    assert len(trades) == 1
    t = trades[0]
    assert t.asset_code == "TIE"
    assert t.asset_type == AssetType.EQUITY
    assert t.action == TradeAction.BUY
    assert t.price == Decimal("0.740625")
    assert t.quantity == Decimal("1420.421941")
    assert t.date == datetime(2026, 7, 21, 17, 43, 18)


def test_reconcile_trades_deduplication():
    from src.sync.models import PendingTrade

    reconciler = Reconciler()

    trade_date = datetime(2026, 7, 22, 10, 30, 0)

    # 1. Batch contains duplicate trades (e.g. PDF and XML of same trade)
    parsed_trades = [
        ParsedTrade(
            asset_code="TIE",
            asset_type=AssetType.EQUITY,
            action=TradeAction.BUY,
            quantity=Decimal("100.00"),
            price=Decimal("1.20"),
            date=trade_date,
        ),
        ParsedTrade(
            asset_code="TIE",
            asset_type=AssetType.EQUITY,
            action=TradeAction.BUY,
            quantity=Decimal("100.00"),
            price=Decimal("1.20"),
            date=trade_date,
        ),  # Duplicate
        ParsedTrade(
            asset_code="AFA",
            asset_type=AssetType.FOREIGN_EQUITY,
            action=TradeAction.BUY,
            quantity=Decimal("50.00"),
            price=Decimal("2.50"),
            date=trade_date,
        ),
    ]

    # 2. Existing pending trades list has one of the parsed trades
    pending_trades = [
        PendingTrade(
            id="p1",
            asset_code="AFA",
            asset_type=AssetType.FOREIGN_EQUITY,
            action=TradeAction.BUY,
            quantity=Decimal("50.00"),
            price=Decimal("2.50"),
            date=trade_date,
            source="email",
            status="pending",
        )
    ]

    report = reconciler.reconcile(
        parsed_holdings=[],
        local_holdings=[],
        parsed_cash=Decimal("0"),
        local_cash=Decimal("0"),
        parsed_trades=parsed_trades,
        local_trades=[],
        pending_trades=pending_trades,
    )

    # We expect AFA to be skipped because it is already pending
    # We expect only ONE TIE trade to be unmatched because the duplicate is filtered out
    assert len(report.unmatched_trades) == 1
    assert report.unmatched_trades[0].asset_code == "TIE"


def test_parse_xml_ipo_trade_confirmation():
    parser = EmailStatementParser("localhost", 993, "test", "pass")

    xml_data = """<CreditNote xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2" xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" xmlns="urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2">
    <cbc:ID>A022026793308491</cbc:ID>
    <cbc:IssueDate>2026-07-21</cbc:IssueDate>
    <cbc:IssueTime>05:37:51</cbc:IssueTime>
    <cbc:Note>Hisse Halka Arz Talep Girişi</cbc:Note>
    <cac:CreditNoteLine>
        <cbc:ID>43</cbc:ID>
        <cac:Item>
            <cbc:Name>Yatırım/Vadesiz TL Teminatı</cbc:Name>
        </cac:Item>
        <cac:Price>
            <cbc:PriceAmount currencyID="TRY">340.00</cbc:PriceAmount>
        </cac:Price>
    </cac:CreditNoteLine>
    <cac:CreditNoteLine>
        <cbc:ID>45</cbc:ID>
        <cac:Item>
            <cbc:Description>17,00</cbc:Description>
            <cbc:Name>Talep Adedi</cbc:Name>
        </cac:Item>
    </cac:CreditNoteLine>
    <cac:CreditNoteLine>
        <cbc:ID>51</cbc:ID>
        <cac:Item>
            <cbc:Description>METEN</cbc:Description>
            <cbc:Name>Kıymet Kodu</cbc:Name>
        </cac:Item>
    </cac:CreditNoteLine>
    <cac:CreditNoteLine>
        <cbc:ID>53</cbc:ID>
        <cac:Item>
            <cbc:Description>20.00000000</cbc:Description>
            <cbc:Name>Talep Fiyatı</cbc:Name>
        </cac:Item>
    </cac:CreditNoteLine>
    </CreditNote>"""

    trades = parser.parse_xml_trade_confirmation(xml_data.encode("utf-8"))
    assert len(trades) == 1
    t = trades[0]
    assert t.asset_code == "METEN"
    assert t.asset_type == AssetType.EQUITY
    assert t.action == TradeAction.BUY
    assert t.price == Decimal("20")
    assert t.quantity == Decimal("17")
    assert t.date == datetime(2026, 7, 21, 5, 37, 51)


def test_sync_coordinator_out_of_order_trades_sorting():
    from unittest.mock import MagicMock

    from src.core.config import SyncConfig
    from src.sync.coordinator import SyncCoordinator

    config = SyncConfig(auto_apply_trades=True)
    storage = MagicMock()
    storage.get_holdings.return_value = []
    storage.get_cash_balance.return_value = Decimal("10000.00")
    storage.get_trades.return_value = []
    storage.get_pending_trades.return_value = []

    tracker = MagicMock()

    coordinator = SyncCoordinator(config=config, storage=storage, tracker=tracker)

    # Mock parser attachments: SELL dekont comes first in IMAP, BUY dekont comes second
    date_buy = datetime(2026, 7, 20, 10, 0, 0)
    date_sell = datetime(2026, 7, 20, 15, 0, 0)

    trade_sell = ParsedTrade(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        action=TradeAction.SELL,
        quantity=Decimal("50"),
        price=Decimal("2.0"),
        date=date_sell,
    )
    trade_buy = ParsedTrade(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        action=TradeAction.BUY,
        quantity=Decimal("100"),
        price=Decimal("1.5"),
        date=date_buy,
    )

    with pytest.MonkeyPatch().context() as mp:
        mp.setattr(
            coordinator.parser,
            "fetch_unread_attachments",
            lambda sender_filter="": [("sell.pdf", b"1"), ("buy.pdf", b"2")],
        )
        mp.setattr(
            coordinator.parser,
            "parse_trade_confirmation",
            MagicMock(side_effect=[[trade_sell], [trade_buy]]),
        )
        coordinator.run_email_sync()

    # Verify that record_trade was called for BUY first, then SELL second
    calls = tracker.record_trade.call_args_list
    assert len(calls) == 2
    assert calls[0].kwargs["action"] == TradeAction.BUY
    assert calls[0].kwargs["timestamp"] == date_buy
    assert calls[1].kwargs["action"] == TradeAction.SELL
    assert calls[1].kwargs["timestamp"] == date_sell


def test_reconcile_and_apply_creates_pending_trades_when_auto_apply_false():
    from unittest.mock import MagicMock

    from src.core.config import SyncConfig
    from src.core.models import AssetType, Holding
    from src.sync.coordinator import SyncCoordinator
    from src.sync.models import ParsedHolding

    config = SyncConfig(auto_apply_trades=False)
    storage = MagicMock()
    # Local DB has 10 TTE, we parse 15 TTE (quantity diff of +5 -> BUY 5)
    # Local DB has 10 TIV, we parse 0 TIV (closed holding -> SELL 10)
    # Local DB has 0 YAY, we parse 5 YAY (new holding -> BUY 5)
    storage.get_holdings.return_value = [
        Holding(
            asset_code="TTE",
            asset_type=AssetType.EQUITY,
            quantity=Decimal("10"),
            cost_basis=Decimal("100"),
            purchase_date=datetime.now().date(),
        ),
        Holding(
            asset_code="TIV",
            asset_type=AssetType.EQUITY,
            quantity=Decimal("10"),
            cost_basis=Decimal("50"),
            purchase_date=datetime.now().date(),
        ),
    ]
    storage.get_cash_balance.return_value = Decimal("0")
    storage.get_trades.return_value = []
    storage.get_pending_trades.return_value = []

    tracker = MagicMock()
    coordinator = SyncCoordinator(config=config, storage=storage, tracker=tracker)

    parsed_portfolio = ParsedPortfolio(
        holdings=[
            ParsedHolding(
                asset_code="TTE",
                asset_type=AssetType.EQUITY,
                quantity=Decimal("15"),
                cost_basis=Decimal("110"),
                current_nav=Decimal("115"),
            ),
            ParsedHolding(
                asset_code="YAY",
                asset_type=AssetType.FOREIGN_EQUITY,
                quantity=Decimal("5"),
                cost_basis=Decimal("200"),
                current_nav=Decimal("210"),
            ),
        ],
        cash_balance=Decimal("0"),
        statement_date=datetime.now(),
    )

    result = coordinator._reconcile_and_apply(
        parsed_portfolio, "browser", datetime.now()
    )

    # We expect 3 pending trades to be created.
    assert result.pending_trades_created == 3
    assert storage.save_pending_trade.call_count == 3
    assert not tracker.sync_holding.called
    assert not tracker.record_trade.called


def test_reconcile_and_apply_records_trades_when_auto_apply_true():
    from unittest.mock import MagicMock

    from src.core.config import SyncConfig
    from src.core.models import AssetType, Holding
    from src.sync.coordinator import SyncCoordinator
    from src.sync.models import ParsedHolding

    config = SyncConfig(auto_apply_trades=True)
    storage = MagicMock()
    # Local DB has 15 TTE, we parse 10 TTE (quantity diff of -5 -> SELL 5)
    storage.get_holdings.return_value = [
        Holding(
            asset_code="TTE",
            asset_type=AssetType.EQUITY,
            quantity=Decimal("15"),
            cost_basis=Decimal("100"),
            purchase_date=datetime.now().date(),
        ),
    ]
    storage.get_cash_balance.return_value = Decimal("0")
    storage.get_trades.return_value = []
    storage.get_pending_trades.return_value = []

    tracker = MagicMock()
    coordinator = SyncCoordinator(config=config, storage=storage, tracker=tracker)

    parsed_portfolio = ParsedPortfolio(
        holdings=[
            ParsedHolding(
                asset_code="TTE",
                asset_type=AssetType.EQUITY,
                quantity=Decimal("10"),
                cost_basis=Decimal("110"),
                current_nav=Decimal("115"),
            ),
        ],
        cash_balance=Decimal("0"),
        statement_date=datetime.now(),
    )

    coordinator._reconcile_and_apply(parsed_portfolio, "browser", datetime.now())

    # We expect record_trade to be called once for SELL
    assert tracker.record_trade.call_count == 1
    assert storage.save_pending_trade.call_count == 0
    # tracker.sync_holding will be called because auto_apply_trades=True
    assert tracker.sync_holding.call_count == 1


def test_parse_turkish_number_single_dot_decimal():
    from src.core.utils import parse_turkish_number

    # Single dot without comma should be preserved as decimal (e.g. TEFAS price 1.234 or 1.234567)
    assert parse_turkish_number("1.234") == Decimal("1.234")
    assert parse_turkish_number("1.234567") == Decimal("1.234567")
    # Multiple dots without comma should be treated as thousand separators
    assert parse_turkish_number("1.234.567") == Decimal("1234567")
    # Dot and comma format (1.234,56)
    assert parse_turkish_number("1.234,56") == Decimal("1234.56")


def test_reconcile_and_apply_auto_apply_deduplication():
    from unittest.mock import MagicMock

    from src.core.config import SyncConfig
    from src.core.models import AssetType, Trade, TradeAction
    from src.sync.coordinator import SyncCoordinator
    from src.sync.models import ParsedHolding

    config = SyncConfig(auto_apply_trades=True)
    storage = MagicMock()
    storage.get_holdings.return_value = []
    storage.get_cash_balance.return_value = Decimal("0")
    # Simulate a trade already recorded in local_trades today
    storage.get_trades.return_value = [
        Trade(
            id="t1",
            asset_code="AFA",
            asset_type=AssetType.FOREIGN_EQUITY,
            action=TradeAction.BUY,
            quantity=Decimal("10"),
            price=Decimal("100"),
            date=datetime.now(),
        )
    ]
    storage.get_pending_trades.return_value = []

    tracker = MagicMock()
    coordinator = SyncCoordinator(config=config, storage=storage, tracker=tracker)

    parsed_portfolio = ParsedPortfolio(
        holdings=[
            ParsedHolding(
                asset_code="AFA",
                asset_type=AssetType.FOREIGN_EQUITY,
                quantity=Decimal("10"),
                cost_basis=Decimal("100"),
                current_nav=Decimal("105"),
            ),
        ],
        cash_balance=Decimal("0"),
        statement_date=datetime.now(),
    )

    coordinator._reconcile_and_apply(parsed_portfolio, "excel", datetime.now())

    # Trade should be skipped as duplicate
    assert tracker.record_trade.call_count == 0


def test_rejected_pending_trades_not_recreated():
    from unittest.mock import MagicMock

    from src.core.config import SyncConfig
    from src.core.models import AssetType, TradeAction
    from src.sync.coordinator import SyncCoordinator
    from src.sync.models import ParsedHolding, PendingTrade

    config = SyncConfig(auto_apply_trades=False)
    storage = MagicMock()
    storage.get_holdings.return_value = []
    storage.get_cash_balance.return_value = Decimal("0")
    storage.get_trades.return_value = []
    # Simulate a rejected pending trade
    rejected_pt = PendingTrade(
        id="pt1",
        asset_code="AFA",
        asset_type=AssetType.FOREIGN_EQUITY,
        action=TradeAction.BUY,
        quantity=Decimal("10"),
        price=Decimal("100"),
        date=datetime.now(),
        source="excel",
        status="rejected",
    )
    storage.get_pending_trades.return_value = [rejected_pt]

    tracker = MagicMock()
    coordinator = SyncCoordinator(config=config, storage=storage, tracker=tracker)

    parsed_portfolio = ParsedPortfolio(
        holdings=[
            ParsedHolding(
                asset_code="AFA",
                asset_type=AssetType.FOREIGN_EQUITY,
                quantity=Decimal("10"),
                cost_basis=Decimal("100"),
                current_nav=Decimal("105"),
            ),
        ],
        cash_balance=Decimal("0"),
        statement_date=datetime.now(),
    )

    result = coordinator._reconcile_and_apply(parsed_portfolio, "excel", datetime.now())

    # Rejected pending trade should prevent re-creating pending trade
    assert result.pending_trades_created == 0
    assert storage.save_pending_trade.call_count == 0

