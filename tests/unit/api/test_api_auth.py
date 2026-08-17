import os
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.dashboard.api import router
from src.dashboard.server import create_app


def test_auth_login_with_correct_password():

    with patch.dict(os.environ, {"DASHBOARD_PASSWORD": "SuperSecretPassword123!"}):
        app = create_app(router)
        client = TestClient(app)

        response = client.post("/api/v1/auth/login", json={"password": "SuperSecretPassword123!"})
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "token" in data
        assert "medici_session" in response.cookies
        assert "medici_csrf" in response.cookies


def test_auth_login_with_incorrect_password_rejected():
    with patch.dict(os.environ, {"DASHBOARD_PASSWORD": "SuperSecretPassword123!"}):
        app = create_app(router)
        client = TestClient(app)

        response = client.post("/api/v1/auth/login", json={"password": "WrongPassword!"})
        assert response.status_code == 401
        assert response.json()["detail"] == "Hatalı şifre"
        assert "medici_session" not in response.cookies


def test_auth_login_empty_password_rejected():
    with patch.dict(os.environ, {"DASHBOARD_PASSWORD": "SuperSecretPassword123!"}):
        app = create_app(router)
        client = TestClient(app)

        response = client.post("/api/v1/auth/login", json={"password": ""})
        assert response.status_code == 401


def test_auth_register_disabled_by_default():
    with patch.dict(os.environ, {"DASHBOARD_PASSWORD": "SuperSecretPassword123!"}, clear=False):
        if "ALLOW_REGISTRATION" in os.environ:
            del os.environ["ALLOW_REGISTRATION"]
        app = create_app(router)
        client = TestClient(app)

        response = client.post(
            "/api/v1/auth/register",
            json={"name": "Attacker", "email": "attacker@evil.com", "password": "password"},
        )
        assert response.status_code == 403
        assert "disabled" in response.json()["detail"].lower()


def test_csrf_validation_on_mutating_requests():
    with patch.dict(os.environ, {"DASHBOARD_PASSWORD": "SuperSecretPassword123!", "ALLOW_UNAUTHENTICATED": "0"}, clear=False):
        # Remove pytest current test env temporarily for middleware strict check
        pytest_var = os.environ.pop("PYTEST_CURRENT_TEST", None)
        try:
            from unittest.mock import MagicMock
            app = create_app(router)
            app.state.storage = MagicMock()
            client = TestClient(app)

            # 1. Login to get session and csrf token
            login_res = client.post("/api/v1/auth/login", json={"password": "SuperSecretPassword123!"})
            assert login_res.status_code == 200
            csrf_token = login_res.cookies.get("medici_csrf")
            session_cookie = login_res.cookies.get("medici_session")

            # 2. Mutating request with valid CSRF header -> Allowed (or proceeds to handler)
            headers = {"X-CSRF-Token": csrf_token}
            cookies = {"medici_session": session_cookie, "medici_csrf": csrf_token}
            res_valid = client.post("/api/v1/balance", json={"amount": 1000}, headers=headers, cookies=cookies)
            assert res_valid.status_code != 403  # Allowed past CSRF

            # 3. Mutating request without CSRF header -> 403 Forbidden
            res_invalid = client.post("/api/v1/balance", json={"amount": 1000}, cookies=cookies)
            assert res_invalid.status_code == 403
            assert "CSRF" in res_invalid.json()["detail"]
        finally:
            if pytest_var is not None:
                os.environ["PYTEST_CURRENT_TEST"] = pytest_var
