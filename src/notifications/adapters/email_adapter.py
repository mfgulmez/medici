import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


class EmailAdapter:
    """Sends emails via SMTP (Gmail App Password)."""

    def __init__(
        self,
        smtp_host: str,
        smtp_port: int,
        username: str,
        password: str,
        from_addr: str,
        to_addr: str,
    ):
        self._host = smtp_host
        self._port = smtp_port
        self._username = username
        self._password = password
        self._from = from_addr
        self._to = to_addr
        self._logger = logging.getLogger(__name__)

    def send_alert(self, subject: str, body: str) -> None:
        """Send a plain text alert email."""
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = f"[Medici Alert] {subject}"
        msg["From"] = self._from
        msg["To"] = self._to
        self._send(msg)

    def send_report(self, subject: str, html_body: str) -> None:
        """Send an HTML report email."""
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"[Medici Report] {subject}"
        msg["From"] = self._from
        msg["To"] = self._to
        msg.attach(MIMEText(html_body, "html", "utf-8"))
        self._send(msg)

    def _send(self, msg: MIMEMultipart | MIMEText) -> None:
        """Send email via SMTP with TLS."""
        try:
            with smtplib.SMTP(self._host, self._port) as server:
                server.starttls()
                server.login(self._username, self._password)
                server.send_message(msg)
                self._logger.info(f"Email sent: {msg['Subject']}")
        except Exception as e:
            self._logger.error(f"Failed to send email: {e}")
            raise
