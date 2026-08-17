import contextvars
import json
import logging
import os
import sys
from datetime import UTC, datetime
from typing import Any

# ContextVar for storing correlation/request IDs across async execution
request_id_var: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "request_id", default=None
)

_SENSITIVE_KEYWORDS = {
    "password",
    "customer_id",
    "isbank_password",
    "isbank_customer_id",
    "smtp_password",
    "imap_password",
    "gemini_api_key",
    "token",
    "secret",
}


class CredentialFilter(logging.Filter):
    """Global logging filter to sanitize sensitive parameters from log output."""

    def filter(self, record: logging.LogRecord) -> bool:
        msg = str(record.msg)
        args_str = str(record.args)
        for keyword in _SENSITIVE_KEYWORDS:
            if keyword in msg.lower() or keyword in args_str.lower():
                record.msg = "[REDACTED — sensitive keyword detected in log record]"
                record.args = ()
                break
        return True


class JSONFormatter(logging.Formatter):
    """Formats log records as structured JSON lines for log aggregators."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        req_id = request_id_var.get()
        if req_id:
            log_entry["correlation_id"] = req_id

        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)

        if hasattr(record, "extra") and isinstance(record.extra, dict):
            log_entry.update(record.extra)

        return json.dumps(log_entry, ensure_ascii=False)


def configure_logging(level: int = logging.INFO) -> None:
    """Configures system-wide logging with formatters and credential security filters."""
    if sys.platform == "win32":
        try:
            import typing

            typing.cast(typing.Any, sys.stdout).reconfigure(encoding="utf-8")
            typing.cast(typing.Any, sys.stderr).reconfigure(encoding="utf-8")
        except AttributeError:
            pass

    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Remove existing handlers to avoid duplicates
    for handler in list(root_logger.handlers):
        root_logger.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)

    use_json = os.getenv("LOG_FORMAT", "").lower() == "json"
    if use_json:
        handler.setFormatter(JSONFormatter())
    else:
        handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )

    handler.addFilter(CredentialFilter())
    root_logger.addHandler(handler)
