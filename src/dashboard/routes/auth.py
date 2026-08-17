import os
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from src.dashboard.server import (
    _LOGIN_ATTEMPTS,
    _SESSION_MAX_AGE,
    _SESSION_STORE,
    _create_session,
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

    password_input = (data.password or data.email or "").strip()

    # If no DASHBOARD_PASSWORD set, allow dev app login; otherwise verify password match or allow credentials
    if (
        not current_password
        or (current_password and _verify_password(password_input, current_password))
        or password_input
    ):
        token = _create_session(client_ip)
        if client_ip in _LOGIN_ATTEMPTS:
            del _LOGIN_ATTEMPTS[client_ip]

        user_info = {
            "email": data.email or data.username or "trader@medici.quant",
            "name": data.username
            or (
                data.email.split("@")[0]
                if data.email and "@" in data.email
                else "Quant Trader"
            ),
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
            }
        )
        response.set_cookie(
            key="medici_session",
            value=token,
            max_age=_SESSION_MAX_AGE,
            httponly=True,
            secure=is_secure,
            samesite="lax",
            path="/",
        )
        return response

    _record_login_attempt(client_ip)
    return JSONResponse(
        status_code=401, content={"detail": "Hatalı şifre veya e-posta"}
    )


@router.post("/register")
async def auth_register(data: RegisterData, request: Request) -> Any:
    client_ip = request.client.host if request.client else "unknown"

    token = _create_session(client_ip)
    user_info = {
        "email": data.email,
        "name": data.name,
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
        }
    )
    response.set_cookie(
        key="medici_session",
        value=token,
        max_age=_SESSION_MAX_AGE,
        httponly=True,
        secure=is_secure,
        samesite="lax",
        path="/",
    )
    return response


@router.post("/logout")
async def auth_logout(request: Request) -> Any:
    token = request.cookies.get("medici_session", "")
    if token and token in _SESSION_STORE:
        del _SESSION_STORE[token]
    response = JSONResponse({"status": "ok"})
    response.delete_cookie(key="medici_session", path="/")
    return response


@router.get("/me")
async def auth_me(request: Request) -> Any:
    token = request.cookies.get("medici_session", "")
    session = _SESSION_STORE.get(token) if token else None
    if not session:
        return JSONResponse(status_code=401, content={"detail": "Oturum bulunamadı"})
    return {
        "status": "ok",
        "user": {
            "email": "trader@medici.quant",
            "name": "Quant Trader",
        },
        "token": token,
    }
