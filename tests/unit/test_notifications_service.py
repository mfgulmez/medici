import pytest
from unittest.mock import MagicMock, patch
from decimal import Decimal
from datetime import datetime
import smtplib

from src.notifications.service import NotificationService
from src.notifications.adapters.email_adapter import EmailAdapter
from src.core.models import Signal, PortfolioSnapshot, TradeAction, SignalType, KAPDisclosure


def test_notification_service_send_signal_alert(sample_signal):
    mock_notifier = MagicMock()
    service = NotificationService(notifier=mock_notifier)
    
    service.send_signal_alert(sample_signal)
    
    mock_notifier.send_report.assert_called_once()
    subject, html = mock_notifier.send_report.call_args[0]
    assert "🟢 BUY" in subject
    assert sample_signal.asset_code in subject
    assert sample_signal.asset_code in html
    assert sample_signal.message in html


def test_notification_service_send_signal_alert_sell():
    mock_notifier = MagicMock()
    service = NotificationService(notifier=mock_notifier)
    sell_sig = Signal(
        id='sig-sell',
        signal_type=SignalType.PROFIT_TAKE,
        asset_code='TIE',
        action=TradeAction.SELL,
        confidence=90,
        message='Sell signal',
        created_at=datetime.now()
    )
    service.send_signal_alert(sell_sig)
    
    mock_notifier.send_report.assert_called_once()
    subject, _ = mock_notifier.send_report.call_args[0]
    assert "🔴 SELL" in subject


def test_notification_service_send_daily_report(sample_portfolio_snapshot, sample_signal):
    mock_notifier = MagicMock()
    service = NotificationService(notifier=mock_notifier)
    
    service.send_daily_report(sample_portfolio_snapshot, [sample_signal])
    
    mock_notifier.send_report.assert_called_once()
    subject, html = mock_notifier.send_report.call_args[0]
    assert "Daily Report" in subject
    assert "10000" in html or "10,000" in html or "10000.00" in html


def test_notification_service_send_weekly_report(sample_portfolio_snapshot, sample_signal):
    mock_notifier = MagicMock()
    service = NotificationService(notifier=mock_notifier)
    
    service.send_weekly_report([sample_portfolio_snapshot], [sample_signal])
    
    mock_notifier.send_report.assert_called_once()
    subject, html = mock_notifier.send_report.call_args[0]
    assert "Weekly Report" in subject
    assert "10000" in html or "10,000" in html or "10000.00" in html


def test_notification_service_send_kap_alert(sample_kap_disclosure):
    mock_notifier = MagicMock()
    service = NotificationService(notifier=mock_notifier)
    
    service.send_kap_alert(sample_kap_disclosure)
    
    mock_notifier.send_report.assert_called_once()
    subject, html = mock_notifier.send_report.call_args[0]
    assert "🟢" in subject
    assert sample_kap_disclosure.stock_code in subject
    assert sample_kap_disclosure.subject[:50] in subject
    assert sample_kap_disclosure.summary_tr in html


def test_notification_service_send_kap_alert_bearish(sample_kap_disclosure):
    mock_notifier = MagicMock()
    service = NotificationService(notifier=mock_notifier)
    sample_kap_disclosure.sentiment = 'BEARISH'
    
    service.send_kap_alert(sample_kap_disclosure)
    
    mock_notifier.send_report.assert_called_once()
    subject, _ = mock_notifier.send_report.call_args[0]
    assert "🔴" in subject


@patch('smtplib.SMTP')
def test_email_adapter_send_alert(mock_smtp_cls):
    mock_server = MagicMock()
    mock_smtp_cls.return_value.__enter__.return_value = mock_server
    
    adapter = EmailAdapter(
        smtp_host="smtp.example.com",
        smtp_port=587,
        username="user@example.com",
        password="secret_password",
        from_addr="from@example.com",
        to_addr="to@example.com"
    )
    
    adapter.send_alert("Test Subject", "Hello World")
    
    mock_smtp_cls.assert_called_once_with("smtp.example.com", 587)
    mock_server.starttls.assert_called_once()
    mock_server.login.assert_called_once_with("user@example.com", "secret_password")
    mock_server.send_message.assert_called_once()
    msg = mock_server.send_message.call_args[0][0]
    assert msg["Subject"] == "[Medici Alert] Test Subject"
    assert msg["From"] == "from@example.com"
    assert msg["To"] == "to@example.com"
    payload = msg.get_payload(decode=True).decode('utf-8')
    assert "Hello World" in payload


@patch('smtplib.SMTP')
def test_email_adapter_send_report(mock_smtp_cls):
    mock_server = MagicMock()
    mock_smtp_cls.return_value.__enter__.return_value = mock_server
    
    adapter = EmailAdapter(
        smtp_host="smtp.example.com",
        smtp_port=587,
        username="user@example.com",
        password="secret_password",
        from_addr="from@example.com",
        to_addr="to@example.com"
    )
    
    adapter.send_report("Report Subject", "<h1>HTML Report</h1>")
    
    mock_smtp_cls.assert_called_once_with("smtp.example.com", 587)
    mock_server.starttls.assert_called_once()
    mock_server.login.assert_called_once_with("user@example.com", "secret_password")
    mock_server.send_message.assert_called_once()
    msg = mock_server.send_message.call_args[0][0]
    assert msg["Subject"] == "[Medici Report] Report Subject"
    html_part = msg.get_payload()[0]
    payload = html_part.get_payload(decode=True).decode('utf-8')
    assert "HTML Report" in payload


@patch('smtplib.SMTP')
def test_email_adapter_send_error(mock_smtp_cls):
    mock_server = MagicMock()
    mock_smtp_cls.return_value.__enter__.return_value = mock_server
    mock_server.send_message.side_effect = smtplib.SMTPException("Failed to send")
    
    adapter = EmailAdapter(
        smtp_host="smtp.example.com",
        smtp_port=587,
        username="user@example.com",
        password="secret_password",
        from_addr="from@example.com",
        to_addr="to@example.com"
    )
    
    with pytest.raises(smtplib.SMTPException, match="Failed to send"):
        adapter.send_alert("Fail Subject", "Body")
