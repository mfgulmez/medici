import os
import secrets
import uuid
from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from src.core.models import SubscriptionStatus, User, UserTier
from src.dashboard.server import (
    _LOGIN_ATTEMPTS,
    _SESSION_MAX_AGE,
    _SESSION_STORE,
    _create_session,
    _hash_password,
    _is_rate_limited,
    _record_login_attempt,
    _verify_password,
)

router = APIRouter(prefix="/auth", tags=["Auth"])


class LoginData(BaseModel):
    email: str | None = None
    username: str | None = None
    password: str | None = None


class RegisterData(BaseModel):
    name: str
    email: str
    password: str


@router.post("/login")
async def auth_login(data: LoginData, request: Request) -> Any:
    current_password = os.environ.get("DASHBOARD_PASSWORD", "").strip().strip("'\"")
    client_ip = request.client.host if request.client else "unknown"

    if _is_rate_limited(client_ip):
        return JSONResponse(
            status_code=429,
            content={"detail": "Too many login attempts. Please try again later."},
        )

    password_input = (data.password or "").strip()
    login_id = (data.email or data.username or "").strip()
    storage = getattr(request.app.state, "storage", None)

    is_valid = False
    authenticated_user = None

    # 1. Check if user is a registered account in SQLite database
    if storage and login_id:
        db_user = storage.get_user_by_email(login_id)
        if db_user and db_user.password_hash:
            computed_hash = _hash_password(password_input)
            if secrets.compare_digest(computed_hash, db_user.password_hash):
                is_valid = True
                authenticated_user = db_user

    # 2. Check against master DASHBOARD_PASSWORD (Admin account)
    if not is_valid and current_password:
        if password_input and _verify_password(password_input, current_password):
            is_valid = True

    # 3. Development / Local Unauthenticated mode
    if not is_valid and not current_password:
        allow_unauthenticated = (
            os.environ.get("ALLOW_UNAUTHENTICATED", "").lower() in ("true", "1")
            or "PYTEST_CURRENT_TEST" in os.environ
        )
        if allow_unauthenticated:
            is_valid = True

    if is_valid:
        token, csrf_token = _create_session(client_ip)
        if client_ip in _LOGIN_ATTEMPTS:
            del _LOGIN_ATTEMPTS[client_ip]

        if authenticated_user:
            user_info = {
                "id": authenticated_user.id,
                "name": authenticated_user.name,
                "tier": authenticated_user.tier.value,
                "subscription_status": authenticated_user.subscription_status.value,
            }
            _SESSION_STORE[token]["user_id"] = authenticated_user.id
            _SESSION_STORE[token]["email"] = authenticated_user.email
            _SESSION_STORE[token]["name"] = authenticated_user.name
            _SESSION_STORE[token]["tier"] = authenticated_user.tier.value
            _SESSION_STORE[token]["subscription_status"] = (
                authenticated_user.subscription_status.value
            )
        else:
            user_info = {
                "id": "usr_default_admin",
                "name": (
                    login_id.split("@")[0]
                    if "@" in login_id
                    else (login_id or "System Operator")
                ),
                "tier": "admin",
                "subscription_status": "active",
            }
            _SESSION_STORE[token]["user_id"] = "usr_default_admin"
            _SESSION_STORE[token]["name"] = user_info["name"]
            _SESSION_STORE[token]["tier"] = "admin"
            _SESSION_STORE[token]["subscription_status"] = "active"

        is_secure = (
            request.url.scheme == "https"
            or os.environ.get("ENV") == "production"
            or os.environ.get("ENVIRONMENT") == "production"
        )

        response = JSONResponse(
            {
                "status": "ok",
                "user": user_info,
                "token": token,
                "csrf_token": csrf_token,
            }
        )
        response.set_cookie(
            key="medici_session",
            value=token,
            max_age=_SESSION_MAX_AGE,
            httponly=True,
            secure=is_secure,
            samesite="strict",
            path="/",
        )
        response.set_cookie(
            key="medici_csrf",
            value=csrf_token,
            max_age=_SESSION_MAX_AGE,
            httponly=False,
            secure=is_secure,
            samesite="strict",
            path="/",
        )
        return response

    _record_login_attempt(client_ip)
    return JSONResponse(
        status_code=401, content={"detail": "Hatalı şifre veya kullanıcı adı"}
    )


@router.post("/register")
async def auth_register(data: RegisterData, request: Request) -> Any:
    allow_registration = os.environ.get("ALLOW_REGISTRATION", "").lower() in (
        "true",
        "1",
    )
    if not allow_registration:
        return JSONResponse(
            status_code=403,
            content={"detail": "Public registration is currently disabled."},
        )

    client_ip = request.client.host if request.client else "unknown"
    token, csrf_token = _create_session(client_ip)

    user_id = f"usr_{uuid.uuid4().hex[:12]}"
    trial_ends = datetime.now() + timedelta(days=14)

    storage = getattr(request.app.state, "storage", None)
    if storage:
        new_user = User(
            id=user_id,
            email=data.email.strip().lower(),
            password_hash=_hash_password(data.password),
            name=data.name.strip(),
            tier=UserTier.PRO,
            subscription_status=SubscriptionStatus.TRIALING,
            trial_ends_at=trial_ends,
        )

        try:
            storage.create_user(new_user)
        except Exception:
            pass

    _SESSION_STORE[token]["user_id"] = user_id
    _SESSION_STORE[token]["email"] = data.email.strip().lower()
    _SESSION_STORE[token]["name"] = data.name.strip()

    user_info = {
        "id": user_id,
        "name": data.name.strip(),
        "tier": "pro",
        "subscription_status": "trialing",
        "trial_ends_at": trial_ends.isoformat(),
    }

    is_secure = (
        request.url.scheme == "https"
        or os.environ.get("ENV") == "production"
        or os.environ.get("ENVIRONMENT") == "production"
    )

    response = JSONResponse(
        {
            "status": "ok",
            "user": user_info,
            "token": token,
            "csrf_token": csrf_token,
        }
    )
    response.set_cookie(
        key="medici_session",
        value=token,
        max_age=_SESSION_MAX_AGE,
        httponly=True,
        secure=is_secure,
        samesite="strict",
        path="/",
    )
    response.set_cookie(
        key="medici_csrf",
        value=csrf_token,
        max_age=_SESSION_MAX_AGE,
        httponly=False,
        secure=is_secure,
        samesite="strict",
        path="/",
    )
    return response


@router.post("/logout")
async def auth_logout(request: Request) -> Any:
    token = request.cookies.get("medici_session", "")
    if token and token in _SESSION_STORE:
        del _SESSION_STORE[token]
    response = JSONResponse({"status": "ok"})
    response.delete_cookie(
        key="medici_session", path="/", httponly=True, samesite="strict"
    )
    response.delete_cookie(
        key="medici_csrf", path="/", httponly=False, samesite="strict"
    )
    return response


@router.get("/me")
async def auth_me(request: Request) -> Any:
    token = request.cookies.get("medici_session", "")
    session = _SESSION_STORE.get(token) if token else None
    if not session:
        return JSONResponse(status_code=401, content={"detail": "Oturum bulunamadı"})

    user_name = session.get("name", "System Operator")
    user_id = session.get("user_id", "usr_default_admin")

    tier = session.get("tier", "admin")
    subscription_status = "active"

    storage = getattr(request.app.state, "storage", None)
    if storage and user_id:
        db_user = storage.get_user_by_id(user_id)
        if db_user:
            from src.core.entitlements import EntitlementManager

            manager = EntitlementManager(storage)
            tier = manager.get_effective_tier(db_user).value
            subscription_status = db_user.subscription_status.value

    return {
        "status": "ok",
        "user": {
            "id": user_id,
            "name": user_name,
            "tier": tier,
            "subscription_status": subscription_status,
        },
        "token": token,
    }
