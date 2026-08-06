from datetime import datetime
from jinja2 import Environment, FileSystemLoader, select_autoescape
import os
from src.core.ports import NotificationPort
from src.core.models import (
    Signal,
    PortfolioSnapshot,
    TradeAction,
    SignalType,
    KAPDisclosure,
)
from src.core.exceptions import MediciError


class NotificationService:
    """Orchestrates notification delivery."""

    def __init__(self, notifier: NotificationPort, templates_dir: str | None = None):
        self._notifier = notifier
        template_path = templates_dir or os.path.join(
            os.path.dirname(__file__), "templates"
        )
        self._jinja = Environment(
            loader=FileSystemLoader(template_path),
            autoescape=select_autoescape(["html"]),
        )

    def send_signal_alert(self, signal: Signal) -> None:
        """Send immediate email alert for a trading signal."""
        template = self._jinja.get_template("signal_alert.html")
        html = template.render(signal=signal, now=datetime.now())
        action_emoji = "🟢 BUY" if signal.action == TradeAction.BUY else "🔴 SELL"
        self._notifier.send_report(f"{action_emoji} Signal: {signal.asset_code}", html)

    def send_daily_report(
        self, snapshot: PortfolioSnapshot, signals: list[Signal]
    ) -> None:
        """Send daily portfolio summary email."""
        template = self._jinja.get_template("daily_report.html")
        html = template.render(snapshot=snapshot, signals=signals, now=datetime.now())
        self._notifier.send_report(
            f"Daily Report - {datetime.now().strftime('%d/%m/%Y')}", html
        )

    def send_weekly_report(
        self, snapshots: list[PortfolioSnapshot], signals: list[Signal]
    ) -> None:
        """Send weekly performance summary."""
        template = self._jinja.get_template("weekly_report.html")
        html = template.render(snapshots=snapshots, signals=signals, now=datetime.now())
        self._notifier.send_report(
            f"Weekly Report - {datetime.now().strftime('%d/%m/%Y')}", html
        )

    def send_kap_alert(self, disc: KAPDisclosure) -> None:
        """Send immediate email alert for a KAP disclosure."""
        template = self._jinja.get_template("kap_alert.html")
        html = template.render(disc=disc, now=datetime.now())
        sentiment_emoji = "🟢" if disc.sentiment == "BULLISH" else "🔴"
        self._notifier.send_report(
            f"{sentiment_emoji} KAP Sinyali ({disc.stock_code}): {disc.subject[:50]}...",
            html,
        )
