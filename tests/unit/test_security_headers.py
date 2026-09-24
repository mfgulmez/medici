import os
import re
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
        assert "form-action 'self'" in csp
        assert "https://browser.sentry-cdn.com" in csp
        assert "https://fonts.googleapis.com" not in csp
        assert "https://fonts.gstatic.com" not in csp
        assert "https://*.sentry.io" in csp
        assert "report-uri https://o0.ingest.sentry.io/api/000000/security/?sentry_key=000000" in csp
        # In strict production, ws:// dev servers should not be present
        assert "ws://localhost:*" not in csp


def test_build_csp_header_with_nonce():
    csp = build_csp_header(nonce="test_nonce_abc123")
    assert "'nonce-test_nonce_abc123'" in csp

    # Ensure script-src directive contains nonce and excludes 'unsafe-inline'
    script_directive = [d.strip() for d in csp.split(";") if d.strip().startswith("script-src")][0]
    assert "'unsafe-inline'" not in script_directive
    assert "'nonce-test_nonce_abc123'" in script_directive
    assert "'self'" in script_directive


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


def test_security_headers_middleware_dynamic_nonce_per_request():
    app = create_app(router)
    client = TestClient(app)

    res1 = client.get("/health")
    res2 = client.get("/health")
    assert res1.status_code == 200
    assert res2.status_code == 200

    csp1 = res1.headers["content-security-policy"]
    csp2 = res2.headers["content-security-policy"]

    match1 = re.search(r"'nonce-([A-Za-z0-9_-]+)'", csp1)
    match2 = re.search(r"'nonce-([A-Za-z0-9_-]+)'", csp2)
    assert match1 is not None, f"Nonce missing in CSP: {csp1}"
    assert match2 is not None, f"Nonce missing in CSP: {csp2}"

    nonce1 = match1.group(1)
    nonce2 = match2.group(1)
    assert len(nonce1) >= 16
    assert len(nonce2) >= 16
    assert nonce1 != nonce2, "Nonces across consecutive requests must be distinct"


def test_security_headers_present_on_error_response():
    with patch.dict(os.environ, {"DASHBOARD_PASSWORD": "SecretPassword123!"}):
        app = create_app(router)
        client = TestClient(app)

        # Invalid login attempt returns 401
        response = client.post(
            "/api/v1/auth/login", json={"password": "WrongPassword!"}
        )
        assert response.status_code == 401
        csp = response.headers.get("content-security-policy", "")
        assert "'nonce-" in csp
        assert response.headers["x-frame-options"] == "DENY"
        assert response.headers["x-content-type-options"] == "nosniff"


def test_security_headers_present_on_redirect():
    env_patch = {"DASHBOARD_PASSWORD": "SecretPassword123!", "ALLOW_UNAUTHENTICATED": "0"}
    with patch.dict(os.environ, env_patch):
        # Temporarily hide PYTEST_CURRENT_TEST to trigger auth redirect
        pytest_env = os.environ.pop("PYTEST_CURRENT_TEST", None)
        try:
            app = create_app(router)
            client = TestClient(app)

            # Unauthenticated request to protected route returns 302
            response = client.get("/", follow_redirects=False)
            assert response.status_code == 302
            csp = response.headers.get("content-security-policy", "")
            assert "'nonce-" in csp
            assert response.headers["x-frame-options"] == "DENY"
        finally:
            if pytest_env is not None:
                os.environ["PYTEST_CURRENT_TEST"] = pytest_env


def test_security_headers_present_on_404():
    app = create_app(router)
    client = TestClient(app)

    response = client.get("/api/non-existent-endpoint-12345")
    assert response.status_code == 404
    assert "content-security-policy" in response.headers
    assert response.headers["x-frame-options"] == "DENY"
