import smtplib
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

from src.core.models import (
    Signal,
    SignalType,
    TradeAction,
)
from src.notifications.adapters.email_adapter import EmailAdapter
from src.notifications.renderer import TemplateRenderer
from src.notifications.service import NotificationService


def test_notification_service_send_signal_alert(sample_signal):
    mock_notifier = MagicMock()
    service = NotificationService(notifier=mock_notifier)

    service.send_signal_alert(sample_signal)

    mock_notifier.send_report.assert_called_once()
    subject, html = mock_notifier.send_report.call_args[0]
    assert "🟢 AL" in subject
    assert sample_signal.asset_code in subject
    assert sample_signal.asset_code in html
    assert sample_signal.message in html


def test_notification_service_send_signal_alert_sell():
    mock_notifier = MagicMock()
    service = NotificationService(notifier=mock_notifier)
    sell_sig = Signal(
        id="sig-sell",
        signal_type=SignalType.PROFIT_TAKE,
        asset_code="TIE",
        action=TradeAction.SELL,
        confidence=90,
        message="Sell signal",
        created_at=datetime.now(),
    )
    service.send_signal_alert(sell_sig)

    mock_notifier.send_report.assert_called_once()
    subject, _ = mock_notifier.send_report.call_args[0]
    assert "🔴 SAT" in subject


def test_notification_service_send_daily_report(
    sample_portfolio_snapshot, sample_signal
):
    mock_notifier = MagicMock()
    service = NotificationService(notifier=mock_notifier)

    service.send_daily_report(sample_portfolio_snapshot, [sample_signal])

    mock_notifier.send_report.assert_called_once()
    subject, html = mock_notifier.send_report.call_args[0]
    assert "Günlük Rapor" in subject
    assert "10000" in html or "10,000" in html or "10000.00" in html


def test_notification_service_send_weekly_report(
    sample_portfolio_snapshot, sample_signal
):
    mock_notifier = MagicMock()
    service = NotificationService(notifier=mock_notifier)

    service.send_weekly_report([sample_portfolio_snapshot], [sample_signal])

    mock_notifier.send_report.assert_called_once()
    subject, html = mock_notifier.send_report.call_args[0]
    assert "Haftalık Rapor" in subject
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


def test_notification_service_send_system_alert():
    mock_notifier = MagicMock()
    service = NotificationService(notifier=mock_notifier)

    service.send_system_alert("Test Alert", "System message body")

    mock_notifier.send_alert.assert_called_once_with(
        "Test Alert", "System message body"
    )


@patch("smtplib.SMTP")
def test_email_adapter_send_alert(mock_smtp_cls):
    mock_server = MagicMock()
    mock_smtp_cls.return_value.__enter__.return_value = mock_server

    adapter = EmailAdapter(
        smtp_host="smtp.example.com",
        smtp_port=587,
        username="user@example.com",
        password="secret_password",
        from_addr="from@example.com",
        to_addr="to@example.com",
        timeout=10.0,
    )

    adapter.send_alert("Test Subject", "Hello World")

    mock_smtp_cls.assert_called_once_with("smtp.example.com", 587, timeout=10.0)
    mock_server.starttls.assert_called_once()
    mock_server.login.assert_called_once_with("user@example.com", "secret_password")
    mock_server.send_message.assert_called_once()
    msg = mock_server.send_message.call_args[0][0]
    assert "Test Subject" in str(msg["Subject"])
    assert msg["From"] == "from@example.com"
    assert msg["To"] == "to@example.com"
    payload = msg.get_payload(decode=True).decode("utf-8")
    assert "Hello World" in payload


@patch("smtplib.SMTP")
def test_email_adapter_send_report_rfc2046_multipart(mock_smtp_cls):
    mock_server = MagicMock()
    mock_smtp_cls.return_value.__enter__.return_value = mock_server

    adapter = EmailAdapter(
        smtp_host="smtp.example.com",
        smtp_port=587,
        username="user@example.com",
        password="secret_password",
        from_addr="from@example.com",
        to_addr="to@example.com",
        timeout=10.0,
    )

    adapter.send_report("Report Subject", "<h1>HTML Report</h1><p>Body text</p>")

    mock_smtp_cls.assert_called_once_with("smtp.example.com", 587, timeout=10.0)
    mock_server.send_message.assert_called_once()
    msg = mock_server.send_message.call_args[0][0]

    # RFC 2046 check: payload should have 2 parts: text/plain first, text/html second
    parts = msg.get_payload()
    assert len(parts) == 2
    assert parts[0].get_content_type() == "text/plain"
    assert parts[1].get_content_type() == "text/html"

    plain_content = parts[0].get_payload(decode=True).decode("utf-8")
    html_content = parts[1].get_payload(decode=True).decode("utf-8")
    assert "HTML Report" in plain_content
    assert "<h1>HTML Report</h1>" in html_content


@patch("time.sleep")
@patch("smtplib.SMTP")
def test_email_adapter_send_error_retry(mock_smtp_cls, mock_sleep):
    mock_server = MagicMock()
    mock_smtp_cls.return_value.__enter__.return_value = mock_server
    mock_server.send_message.side_effect = smtplib.SMTPException("Failed to send")

    adapter = EmailAdapter(
        smtp_host="smtp.example.com",
        smtp_port=587,
        username="user@example.com",
        password="secret_password",
        from_addr="from@example.com",
        to_addr="to@example.com",
        max_retries=3,
    )

    with pytest.raises(smtplib.SMTPException, match="Failed to send"):
        adapter.send_alert("Fail Subject", "Body")

    # Should attempt 3 times
    assert mock_smtp_cls.call_count == 3
    assert mock_sleep.call_count == 2


def test_template_renderer_html_to_plain_text():
    html = """
    <div>
        <h2>Test Title</h2>
        <p>Paragraph text with <a href="https://example.com">a link</a>.</p>
        <ul>
            <li>Item 1</li>
            <li>Item 2</li>
        </ul>
    </div>
    """
    text = TemplateRenderer.html_to_plain_text(html)
    assert "Test Title" in text
    assert "Paragraph text with a link (https://example.com)." in text
    assert "Item 1" in text
    assert "Item 2" in text
    assert "<" not in text
