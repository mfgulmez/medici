import os
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.dashboard.api import router
from src.dashboard.server import create_app


def test_auth_login_with_correct_password():

    with patch.dict(os.environ, {"DASHBOARD_PASSWORD": "SuperSecretPassword123!"}):
        app = create_app(router)
        client = TestClient(app)

        response = client.post(
            "/api/v1/auth/login", json={"password": "SuperSecretPassword123!"}
        )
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

        response = client.post(
            "/api/v1/auth/login", json={"password": "WrongPassword!"}
        )
        assert response.status_code == 401
        assert "Hatalı şifre" in response.json()["detail"]
        assert "medici_session" not in response.cookies


def test_auth_login_empty_password_rejected():
    with patch.dict(os.environ, {"DASHBOARD_PASSWORD": "SuperSecretPassword123!"}):
        app = create_app(router)
        client = TestClient(app)

        response = client.post("/api/v1/auth/login", json={"password": ""})
        assert response.status_code == 401


def test_auth_register_disabled_by_default():
    with patch.dict(
        os.environ, {"DASHBOARD_PASSWORD": "SuperSecretPassword123!"}, clear=False
    ):
        if "ALLOW_REGISTRATION" in os.environ:
            del os.environ["ALLOW_REGISTRATION"]
        app = create_app(router)
        client = TestClient(app)

        response = client.post(
            "/api/v1/auth/register",
            json={
                "name": "Attacker",
                "email": "attacker@evil.com",
                "password": "password",
            },
        )
        assert response.status_code == 403
        assert "disabled" in response.json()["detail"].lower()


def test_csrf_validation_on_mutating_requests():
    with patch.dict(
        os.environ,
        {"DASHBOARD_PASSWORD": "SuperSecretPassword123!", "ALLOW_UNAUTHENTICATED": "0"},
        clear=False,
    ):
        # Remove pytest current test env temporarily for middleware strict check
        pytest_var = os.environ.pop("PYTEST_CURRENT_TEST", None)
        try:
            from unittest.mock import MagicMock

            app = create_app(router)
            app.state.storage = MagicMock()
            client = TestClient(app)

            # 1. Login to get session and csrf token
            login_res = client.post(
                "/api/v1/auth/login", json={"password": "SuperSecretPassword123!"}
            )
            assert login_res.status_code == 200
            csrf_token = login_res.cookies.get("medici_csrf")
            session_cookie = login_res.cookies.get("medici_session")

            # 2. Mutating request with valid CSRF header -> Allowed (or proceeds to handler)
            headers = {"X-CSRF-Token": csrf_token}
            cookies = {"medici_session": session_cookie, "medici_csrf": csrf_token}
            res_valid = client.post(
                "/api/v1/balance",
                json={"amount": 1000},
                headers=headers,
                cookies=cookies,
            )
            assert res_valid.status_code != 403  # Allowed past CSRF

            # 3. Mutating request without CSRF header -> 403 Forbidden
            res_invalid = client.post(
                "/api/v1/balance", json={"amount": 1000}, cookies=cookies
            )
            assert res_invalid.status_code == 403
            assert "CSRF" in res_invalid.json()["detail"]
        finally:
            if pytest_var is not None:
                os.environ["PYTEST_CURRENT_TEST"] = pytest_var


def test_auth_register_and_login_flow(tmp_path):
    from src.persistence.adapters.sqlite_adapter import SQLiteAdapter

    db_path = str(tmp_path / "auth_test.db")
    storage = SQLiteAdapter(db_path)

    with patch.dict(
        os.environ,
        {"ALLOW_REGISTRATION": "true", "DASHBOARD_PASSWORD": "AdminPassword!"},
    ):
        app = create_app(router)
        app.state.storage = storage
        client = TestClient(app)

        # 1. Register a new user
        reg_res = client.post(
            "/api/v1/auth/register",
            json={
                "name": "Jane Quant",
                "email": "jane@quant.com",
                "password": "JanePassword123!",
            },
        )
        assert reg_res.status_code == 200
        reg_data = reg_res.json()
        assert reg_data["user"]["name"] == "Jane Quant"
        assert reg_data["user"]["tier"] == "pro"
        assert reg_data["user"]["subscription_status"] == "trialing"

        # 2. Login with the newly registered user's credentials
        login_res = client.post(
            "/api/v1/auth/login",
            json={
                "email": "jane@quant.com",
                "password": "JanePassword123!",
            },
        )
        assert login_res.status_code == 200
        login_data = login_res.json()
        assert login_data["user"]["name"] == "Jane Quant"
        assert login_data["user"]["tier"] == "pro"
        assert login_data["user"]["subscription_status"] == "trialing"


def test_auth_cookie_flags_and_logout_flow():
    with patch.dict(os.environ, {"DASHBOARD_PASSWORD": "SuperSecretPassword123!"}):
        app = create_app(router)
        client = TestClient(app)

        # 1. Login and assert Set-Cookie headers
        login_res = client.post(
            "/api/v1/auth/login", json={"password": "SuperSecretPassword123!"}
        )
        assert login_res.status_code == 200

        # In TestClient/httpx, inspect raw Set-Cookie headers
        set_cookie_headers = login_res.headers.get_list("set-cookie")
        cookie_text = " ".join(set_cookie_headers).lower()

        assert "medici_session=" in cookie_text
        assert "samesite=strict" in cookie_text
        assert "httponly" in cookie_text

        # 2. Logout and assert cookies are cleared
        logout_res = client.post("/api/v1/auth/logout")
        assert logout_res.status_code == 200
        logout_cookies = " ".join(logout_res.headers.get_list("set-cookie")).lower()
        assert "medici_session" in logout_cookies
        assert "samesite=strict" in logout_cookies


def test_get_authenticated_user_dependency():
    from fastapi import Depends

    from src.dashboard.deps import get_authenticated_user

    with patch.dict(os.environ, {"DASHBOARD_PASSWORD": "SuperSecretPassword123!"}):
        app = create_app(router)

        @app.get("/api/test-protected-user")
        def protected_endpoint(user=Depends(get_authenticated_user)):
            return {"user_id": user.id, "name": user.name}

        client = TestClient(app)

        # 1. Without credentials -> 401
        res_unauth = client.get("/api/test-protected-user")
        assert res_unauth.status_code == 401

        # 2. Login to obtain session
        login_res = client.post(
            "/api/v1/auth/login", json={"password": "SuperSecretPassword123!"}
        )
        assert login_res.status_code == 200
        token = login_res.json()["token"]

        # 3. Via HttpOnly session cookie -> 200
        res_cookie = client.get(
            "/api/test-protected-user", cookies={"medici_session": token}
        )
        assert res_cookie.status_code == 200
        assert res_cookie.json()["user_id"] == "usr_default_admin"

        # 4. Via Authorization: Bearer fallback -> 200
        res_bearer = client.get(
            "/api/test-protected-user", headers={"Authorization": f"Bearer {token}"}
        )
        assert res_bearer.status_code == 200
        assert res_bearer.json()["user_id"] == "usr_default_admin"
