import logging
import smtplib
import time
from email.header import Header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from src.notifications.renderer import TemplateRenderer


class EmailAdapter:
    """Sends emails via SMTP with TLS, retries, timeouts, and MIME multipart RFC 2046 compliance."""

    def __init__(
        self,
        smtp_host: str,
        smtp_port: int,
        username: str,
        password: str,
        from_addr: str,
        to_addr: str,
        timeout: float = 10.0,
        max_retries: int = 3,
    ):
        self._host = smtp_host
        self._port = smtp_port
        self._username = username
        self._password = password
        self._from = from_addr
        self._to = to_addr
        self._timeout = timeout
        self._max_retries = max_retries
        self._logger = logging.getLogger(__name__)

    def send_alert(self, subject: str, body: str) -> None:
        """Send a plain text alert email."""
        msg = MIMEText(body, "plain", "utf-8")
        full_subject = f"[Medici Alert] {subject}"
        msg["Subject"] = str(Header(full_subject, "utf-8"))
        msg["From"] = str(self._from)
        msg["To"] = str(self._to)
        self._send(msg)

    def send_report(
        self, subject: str, html_body: str, plain_text_body: str | None = None
    ) -> None:
        """Send an HTML report email with plain-text alternative fallback (RFC 2046)."""
        msg = MIMEMultipart("alternative")
        full_subject = f"[Medici Report] {subject}"
        msg["Subject"] = str(Header(full_subject, "utf-8"))
        msg["From"] = str(self._from)
        msg["To"] = str(self._to)

        # Generate plain text alternative if not explicitly provided
        plain_body = plain_text_body or TemplateRenderer.html_to_plain_text(html_body)

        # RFC 2046: text/plain MUST come before text/html in multipart/alternative
        msg.attach(MIMEText(plain_body, "plain", "utf-8"))
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        self._send(msg)

    def _send(self, msg: MIMEMultipart | MIMEText) -> None:
        """Send email via SMTP with TLS, timeout, and exponential backoff retries."""
        last_exception: Exception | None = None
        for attempt in range(1, self._max_retries + 1):
            try:
                with smtplib.SMTP(
                    self._host, self._port, timeout=self._timeout
                ) as server:
                    server.starttls()
                    server.login(self._username, self._password)
                    server.send_message(msg)
                    self._logger.info(f"Email sent successfully: {msg['Subject']}")
                    return
            except (smtplib.SMTPException, OSError, TimeoutError) as e:
                last_exception = e
                self._logger.warning(
                    f"SMTP send attempt {attempt}/{self._max_retries} failed: {e}"
                )
                if attempt < self._max_retries:
                    time.sleep(2 ** (attempt - 1))  # 1s, 2s, 4s backoff

        self._logger.error(
            f"Failed to send email after {self._max_retries} attempts: {last_exception}"
        )
        if last_exception:
            raise last_exception
