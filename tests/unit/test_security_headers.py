import os
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.dashboard.api import router
from src.dashboard.middleware.security_headers import (
    build_csp_header,
)
from src.dashboard.server import create_app


def test_build_csp_header_production():
    with patch.dict(os.environ, {"ENVIRONMENT": "production"}):
        csp = build_csp_header()
        assert "default-src 'self'" in csp
        assert "frame-ancestors 'none'" in csp
        assert "object-src 'none'" in csp
        assert "base-uri 'self'" in csp
        assert "form-action 'self'"
        assert "https://browser.sentry-cdn.com" in csp
        assert "https://fonts.googleapis.com" in csp
        assert "https://fonts.gstatic.com" in csp
        assert "https://*.sentry.io" in csp
        # In strict production, ws:// dev servers should not be present
        assert "ws://localhost:*" not in csp


def test_build_csp_header_development():
    with patch.dict(os.environ, {"ENVIRONMENT": "development"}):
        csp = build_csp_header()
        assert "ws://localhost:*" in csp
        assert "ws://127.0.0.1:*" in csp
        assert "http://localhost:*" in csp


def test_security_headers_present_on_health():
    app = create_app(router)
    client = TestClient(app)

    response = client.get("/health")
    assert response.status_code == 200

    headers = response.headers
    assert "content-security-policy" in headers
    assert "x-frame-options" in headers
    assert headers["x-frame-options"] == "DENY"
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert "camera=()" in headers.get("permissions-policy", "")
    assert "microphone=()" in headers.get("permissions-policy", "")
    assert "geolocation=()" in headers.get("permissions-policy", "")
    assert "max-age=63072000" in headers.get("strict-transport-security", "")
    assert "preload" in headers.get("strict-transport-security", "")


def test_security_headers_present_on_error_response():
    with patch.dict(os.environ, {"DASHBOARD_PASSWORD": "SecretPassword123!"}):
        app = create_app(router)
        client = TestClient(app)

        # Invalid login attempt returns 401
        response = client.post(
            "/api/v1/auth/login", json={"password": "WrongPassword!"}
        )
        assert response.status_code == 401
        assert "content-security-policy" in response.headers
        assert response.headers["x-frame-options"] == "DENY"
        assert response.headers["x-content-type-options"] == "nosniff"


def test_security_headers_present_on_404():
    app = create_app(router)
    client = TestClient(app)

    response = client.get("/api/non-existent-endpoint-12345")
    assert response.status_code == 404
    assert "content-security-policy" in response.headers
    assert response.headers["x-frame-options"] == "DENY"
