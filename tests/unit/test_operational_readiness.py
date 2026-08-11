import json
import logging
import os
import sqlite3
import time
from datetime import datetime, timezone
import pytest
from fastapi.testclient import TestClient

from src.core.logging_config import CredentialFilter, JSONFormatter, request_id_var, configure_logging
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.notifications.adapters.webhook_adapter import WebhookAdapter
from src.dashboard.server import create_app


def test_credential_filter():
    filter_obj = CredentialFilter()
    record = logging.LogRecord("test", logging.INFO, "", 0, "ISBANK_PASSWORD=secret123", (), None)
    filter_obj.filter(record)
    assert "[REDACTED" in record.msg


def test_json_formatter():
    formatter = JSONFormatter()
    request_id_var.set("REQ-12345")
    record = logging.LogRecord("test_logger", logging.INFO, "", 0, "Test log message", (), None)
    output = formatter.format(record)
    data = json.loads(output)
    assert data["message"] == "Test log message"
    assert data["correlation_id"] == "REQ-12345"
    assert data["level"] == "INFO"
    request_id_var.set(None)


def test_sqlite_health_and_slow_query(tmp_path):
    db_file = os.path.join(str(tmp_path), "test.db")
    adapter = SQLiteAdapter(db_file)
    assert adapter.check_health() is True
    assert adapter.get_db_size_mb() >= 0.0

    cursor = adapter.execute_timed("SELECT count(*) FROM schema_migrations")
    assert cursor.fetchone() is not None
    adapter.close()


from fastapi import APIRouter

def test_health_and_metrics_endpoints(tmp_path):
    app = create_app(APIRouter())
    client = TestClient(app)

    resp_liveness = client.get("/health/liveness")
    assert resp_liveness.status_code == 200
    assert resp_liveness.json()["status"] == "alive"

    resp_readiness = client.get("/health/readiness")
    assert resp_readiness.status_code in (200, 503)

    resp_metrics = client.get("/metrics")
    assert resp_metrics.status_code == 200
    assert "active_sessions" in resp_metrics.json()


def test_error_id_generation():
    router = APIRouter()

    @router.get("/error-test")
    def trigger_error():
        raise RuntimeError("Simulated crash")

    app = create_app(router)
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.get("/api/error-test")
    assert resp.status_code == 500
    data = resp.json()
    assert "error_id" in data
    assert data["error_id"].startswith("ERR-")


def test_webhook_adapter(monkeypatch):
    class DummyResponse:
        status = 200
        def __enter__(self): return self
        def __exit__(self, *args): pass

    def mock_urlopen(req, timeout):
        return DummyResponse()

    import urllib.request
    monkeypatch.setattr(urllib.request, "urlopen", mock_urlopen)

    adapter = WebhookAdapter("http://localhost:9999/webhook")
    success = adapter.send_alert("Test Subject", "Test Message")
    assert success is True
