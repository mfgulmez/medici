import json
import logging
import urllib.request
from typing import Any

logger = logging.getLogger(__name__)


class WebhookAdapter:
    """Delivers alert notifications to external webhooks (Slack/Discord/Custom HTTP endpoint)."""

    def __init__(self, webhook_url: str, timeout: float = 5.0):
        self._webhook_url = webhook_url
        self._timeout = timeout

    def send_alert(self, subject: str, message: str) -> bool:
        """Sends alert payload via HTTP POST."""
        if not self._webhook_url:
            return False

        payload = {
            "text": f"*{subject}*\n{message}",
            "subject": subject,
            "message": message,
        }

        try:
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                self._webhook_url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                if 200 <= resp.status < 300:
                    logger.info(f"Webhook alert dispatched successfully: {subject}")
                    return True
                logger.warning(f"Webhook returned status code {resp.status}")
        except Exception as e:
            logger.error(f"Failed to dispatch webhook alert: {e}")

        return False
