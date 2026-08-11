import logging
from datetime import datetime
from typing import Any

from src.core.models import (
    KAPDisclosure,
    PortfolioSnapshot,
    Signal,
    TradeAction,
)
from src.core.ports import NotificationPort
from src.notifications.renderer import TemplateRenderer


class NotificationService:
    """Orchestrates notification delivery using template rendering and notification ports."""

    def __init__(
        self,
        notifier: NotificationPort,
        templates_dir: str | None = None,
        renderer: TemplateRenderer | None = None,
        webhook_adapter: Any | None = None,
    ):
        self._notifier = notifier
        self._renderer = renderer or TemplateRenderer(templates_dir=templates_dir)
        self._webhook_adapter = webhook_adapter
        self._logger = logging.getLogger(__name__)

    def send_system_alert(self, subject: str, message: str) -> None:
        """Send a plain text system alert with fallback webhook dispatch."""
        try:
            self._notifier.send_alert(subject, message)
        except Exception as e:
            self._logger.error(f"Primary notification failed: {e}")
            if self._webhook_adapter:
                self._webhook_adapter.send_alert(subject, message)
            else:
                raise e

    def send_signal_alert(self, signal: Signal) -> None:
        """Send immediate email alert for a trading signal."""
        html = self._renderer.render_template("signal_alert.html", signal=signal)
        action_emoji = "🟢 AL" if signal.action == TradeAction.BUY else "🔴 SAT"
        self._notifier.send_report(f"{action_emoji} Sinyal: {signal.asset_code}", html)

    def send_daily_report(
        self, snapshot: PortfolioSnapshot, signals: list[Signal]
    ) -> None:
        """Send daily portfolio summary email."""
        html = self._renderer.render_template(
            "daily_report.html", snapshot=snapshot, signals=signals
        )
        self._notifier.send_report(
            f"Günlük Rapor - {datetime.now().strftime('%d/%m/%Y')}", html
        )

    def send_weekly_report(
        self, snapshots: list[PortfolioSnapshot], signals: list[Signal]
    ) -> None:
        """Send weekly performance summary."""
        html = self._renderer.render_template(
            "weekly_report.html", snapshots=snapshots, signals=signals
        )
        self._notifier.send_report(
            f"Haftalık Rapor - {datetime.now().strftime('%d/%m/%Y')}", html
        )

    def send_kap_alert(self, disc: KAPDisclosure) -> None:
        """Send immediate email alert for a KAP disclosure."""
        html = self._renderer.render_template("kap_alert.html", disc=disc)
        sentiment_emoji = "🟢" if disc.sentiment == "BULLISH" else "🔴"
        self._notifier.send_report(
            f"{sentiment_emoji} KAP Sinyali ({disc.stock_code}): {disc.subject[:50]}...",
            html,
        )
