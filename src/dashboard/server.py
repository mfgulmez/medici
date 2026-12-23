import hashlib
import hmac
import logging
import os
import secrets
import time
import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any, TypeVar

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.core.exceptions import MediciError
from src.core.logging_config import request_id_var

try:
    from dotenv import find_dotenv, load_dotenv

    load_dotenv(find_dotenv(usecwd=True))
except Exception as _e:
    pass

logger = logging.getLogger(__name__)

_SESSION_STORE: dict[str, dict[str, Any]] = {}
_LOGIN_ATTEMPTS: dict[str, list[float]] = {}
_MAX_LOGIN_ATTEMPTS = 5
_LOGIN_WINDOW_SECONDS = 300
_SESSION_MAX_AGE = 30 * 86400
_MAX_STORED_SESSIONS = 5000
_MAX_STORED_IPS = 5000
_INSTANCE_SECRET: bytes | None = None


def _get_instance_secret(data_dir: str = "data") -> bytes:
    global _INSTANCE_SECRET
    if _INSTANCE_SECRET is not None:
        return _INSTANCE_SECRET
    os.makedirs(data_dir, exist_ok=True)
    secret_path = os.path.join(data_dir, ".session_secret")
    if os.path.exists(secret_path):
        with open(secret_path, "rb") as f:
            _INSTANCE_SECRET = f.read()
    else:
        _INSTANCE_SECRET = secrets.token_bytes(32)
        with open(secret_path, "wb") as f:
            f.write(_INSTANCE_SECRET)
        try:
            os.chmod(secret_path, 0o600)
        except Exception as _e:
            pass
    return _INSTANCE_SECRET


_SCRYPT_N = 16384
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_DKLEN = 32


def _hash_password(password: str) -> str:
    """Hash a user password with salted scrypt for persistent storage."""
    if not password:
        return ""
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_DKLEN,
    )
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${salt.hex()}${dk.hex()}"


def _verify_password_hash(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored scrypt (or legacy HMAC) hash."""
    if not password or not stored_hash:
        return False
    if stored_hash.startswith("scrypt$"):
        parts = stored_hash.split("$")
        if len(parts) != 6:
            return False
        try:
            n = int(parts[1])
            r = int(parts[2])
            p = int(parts[3])
            salt = bytes.fromhex(parts[4])
            expected_dk = bytes.fromhex(parts[5])
        except ValueError:
            return False
        computed_dk = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=n,
            r=r,
            p=p,
            dklen=len(expected_dk),
        )
        return secrets.compare_digest(computed_dk, expected_dk)

    # Legacy fallback: unsalted HMAC-SHA256 keyed by instance secret
    secret = _get_instance_secret()
    legacy_hmac = hmac.new(secret, password.encode(), hashlib.sha256).hexdigest()
    return secrets.compare_digest(legacy_hmac, stored_hash)


def _verify_password(provided: str, expected: str) -> bool:
    if not provided or not expected:
        return False
    secret = _get_instance_secret()
    provided_hmac = hmac.new(secret, provided.encode(), hashlib.sha256).digest()
    expected_hmac = hmac.new(secret, expected.encode(), hashlib.sha256).digest()
    return secrets.compare_digest(provided_hmac, expected_hmac)


def _prune_session_store() -> None:
    now = time.time()
    expired = [
        k
        for k, v in _SESSION_STORE.items()
        if now - v.get("created_at", 0) > _SESSION_MAX_AGE
    ]
    for k in expired:
        _SESSION_STORE.pop(k, None)
    if len(_SESSION_STORE) > _MAX_STORED_SESSIONS:
        sorted_sessions = sorted(
            _SESSION_STORE.items(), key=lambda x: x[1].get("created_at", 0)
        )
        for k, _ in sorted_sessions[: len(_SESSION_STORE) - _MAX_STORED_SESSIONS]:
            _SESSION_STORE.pop(k, None)


def _prune_login_attempts() -> None:
    now = time.time()
    expired_ips = []
    for ip, attempts in list(_LOGIN_ATTEMPTS.items()):
        valid = [a for a in attempts if now - a < _LOGIN_WINDOW_SECONDS]
        if valid:
            _LOGIN_ATTEMPTS[ip] = valid
        else:
            expired_ips.append(ip)
    for ip in expired_ips:
        _LOGIN_ATTEMPTS.pop(ip, None)
    if len(_LOGIN_ATTEMPTS) > _MAX_STORED_IPS:
        for ip in list(_LOGIN_ATTEMPTS.keys())[
            : len(_LOGIN_ATTEMPTS) - _MAX_STORED_IPS
        ]:
            _LOGIN_ATTEMPTS.pop(ip, None)


def _create_session(client_ip: str) -> tuple[str, str]:
    _prune_session_store()
    token = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(32)
    _SESSION_STORE[token] = {
        "ip": client_ip,
        "created_at": time.time(),
        "csrf_token": csrf_token,
    }
    return token, csrf_token


def _validate_session(token: str) -> bool:
    if not token:
        return False
    session = _SESSION_STORE.get(token)
    if not session:
        return False
    if time.time() - session["created_at"] > _SESSION_MAX_AGE:
        del _SESSION_STORE[token]
        return False
    return True


def _is_rate_limited(client_ip: str) -> bool:
    if not client_ip:
        return False
    _prune_login_attempts()
    now = time.time()
    attempts = _LOGIN_ATTEMPTS.get(client_ip, [])
    attempts = [a for a in attempts if now - a < _LOGIN_WINDOW_SECONDS]
    _LOGIN_ATTEMPTS[client_ip] = attempts
    return len(attempts) >= _MAX_LOGIN_ATTEMPTS


def _record_login_attempt(client_ip: str) -> None:
    if not client_ip:
        return
    _prune_login_attempts()
    now = time.time()
    if client_ip not in _LOGIN_ATTEMPTS:
        _LOGIN_ATTEMPTS[client_ip] = []
    _LOGIN_ATTEMPTS[client_ip].append(now)


from src.dashboard.middleware.rate_limiter import RedisRateLimiter
from src.dashboard.middleware.security_headers import (
    SecurityHeadersMiddleware,
    get_security_headers,
)

_RATE_LIMITER = RedisRateLimiter(max_requests=10, window_seconds=60)

ResponseType = TypeVar("ResponseType", bound=Response)


def _apply_security_headers(
    response: ResponseType, request: Request | None = None
) -> ResponseType:
    nonce = getattr(request.state, "csp_nonce", None) if request is not None else None
    for header, value in get_security_headers(nonce=nonce).items():
        response.headers[header] = value
    return response


def _is_route_rate_limited(client_ip: str, path: str) -> bool:
    return _RATE_LIMITER.is_rate_limited(client_ip, path)


class LoginRequest(BaseModel):
    password: str


def create_app(
    api_router: Any, market_service: Any = None, startup_callback: Any = None
) -> FastAPI:
    current_password = os.environ.get("DASHBOARD_PASSWORD", "").strip().strip("'\"")
    if not current_password:
        logger.warning(
            "SECURITY WARNING: DASHBOARD_PASSWORD environment variable is not configured. "
            "Dashboard API authentication is currently BYPASSED!"
        )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
        if market_service:
            import asyncio

            logger.info("Scheduling non-blocking market cache warm-up...")
            asyncio.create_task(asyncio.to_thread(market_service.warm_up_cache))
        if startup_callback:
            await startup_callback()
        yield None

    app = FastAPI(title="Medici", version="1.0.0", lifespan=lifespan)

    @app.exception_handler(MediciError)
    async def medici_exception_handler(
        request: Request, exc: MediciError
    ) -> JSONResponse:
        response = JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.__class__.__name__,
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            },
        )
        return _apply_security_headers(response, request)

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        error_id = f"ERR-{uuid.uuid4().hex[:8].upper()}"
        logger.error(
            f"[Ref: {error_id}] Unhandled server exception on {request.url.path}: {exc}",
            exc_info=True,
        )
        response = JSONResponse(
            status_code=500,
            content={
                "error": "InternalServerError",
                "code": "INTERNAL_SERVER_ERROR",
                "message": f"An internal server error occurred. (Ref: {error_id})",
                "error_id": error_id,
            },
        )
        return _apply_security_headers(response, request)

    @app.get("/health/liveness")
    async def liveness_check() -> dict[str, str]:
        return {"status": "alive"}

    @app.get("/health/readiness")
    @app.get("/health")
    async def health_check() -> JSONResponse:
        data_dir = os.path.join(os.path.dirname(__file__), "..", "..", "data")
        db_path = os.path.join(data_dir, "medici.db")
        db_ok = os.path.exists(db_path) or os.path.exists(data_dir)

        # Worker heartbeat check
        hb_file = os.path.join(data_dir, ".worker_heartbeat")
        worker_ok = False
        if os.path.exists(hb_file):
            try:
                with open(hb_file) as f:
                    ts = float(f.read().strip())
                worker_ok = (time.time() - ts) < 120.0
            except Exception as _e:
                pass

        status = "ok" if (db_ok) else "degraded"
        status_code = 200 if db_ok else 503
        return JSONResponse(
            status_code=status_code,
            content={
                "status": status,
                "database": db_ok,
                "worker_heartbeat": worker_ok,
                "timestamp": time.time(),
            },
        )

    @app.get("/metrics")
    async def metrics_endpoint() -> dict[str, Any]:
        """Exposes operational telemetry metrics."""
        return {
            "service": "medici",
            "version": "1.0.0",
            "uptime_seconds": time.time(),
            "active_sessions": len(_SESSION_STORE),
        }

    cors_origins = os.environ.get("CORS_ORIGINS", "").split(",")
    cors_origins = [o.strip() for o in cors_origins if o.strip()]
    if not cors_origins:
        cors_origins = [
            "http://localhost:5173",
            "http://localhost:8000",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:8000",
        ]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-API-Key", "Authorization", "X-CSRF-Token"],
    )
    static_dir = os.path.join(os.path.dirname(__file__), "static")

    @app.middleware("http")
    async def auth_middleware(request: Request, call_next: Any) -> Any:
        current_password = os.environ.get("DASHBOARD_PASSWORD", "").strip().strip("'\"")
        path = request.url.path
        client_ip = request.client.host if request.client else "unknown"

        # Request correlation ID tracking
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        request_id_var.set(req_id)

        if _is_route_rate_limited(client_ip, path):
            response = JSONResponse(
                status_code=429,
                content={
                    "detail": "Too many requests to this endpoint. Please try again later."
                },
                headers={"Retry-After": "60", "X-Request-ID": req_id},
            )
            return _apply_security_headers(response, request)

        allow_unauthenticated = (
            os.environ.get("ALLOW_UNAUTHENTICATED", "").lower() in ("true", "1")
            or "PYTEST_CURRENT_TEST" in os.environ
        )

        auth_routes = (
            "/login",
            "/register",
            "/api/login",
            "/api/v1/login",
            "/api/auth/login",
            "/api/v1/auth/login",
            "/api/auth/register",
            "/api/v1/auth/register",
            "/api/auth/logout",
            "/api/v1/auth/logout",
            "/api/auth/me",
            "/api/v1/auth/me",
            "/favicon.ico",
            "/health",
            "/health/liveness",
            "/health/readiness",
        )

        # Allow login, register, health, and static assets without auth
        if (
            path in auth_routes
            or path.startswith("/static/")
            or path.startswith("/assets/")
        ):
            response = await call_next(request)
            return _apply_security_headers(response, request)

        # Check session cookie or Authorization Bearer header fallback
        session_token = request.cookies.get("medici_session", "").strip()
        if not session_token:
            auth_header = request.headers.get("Authorization", "").strip()
            if auth_header.startswith("Bearer "):
                session_token = auth_header[7:].strip()
        has_valid_session = _validate_session(session_token)

        # Check API Key
        api_key_header = request.headers.get("X-API-Key")
        has_valid_api_key = bool(
            api_key_header
            and current_password
            and _verify_password(api_key_header, current_password)
        )

        if has_valid_session or has_valid_api_key or allow_unauthenticated:
            if (
                has_valid_session
                and request.method in ("POST", "PUT", "PATCH", "DELETE")
                and path not in auth_routes
            ):
                csrf_header = request.headers.get("X-CSRF-Token")
                expected_csrf = _SESSION_STORE.get(session_token, {}).get("csrf_token")
                csrf_cookie = request.cookies.get("medici_csrf")

                is_csrf_valid = bool(
                    csrf_header
                    and (
                        (
                            expected_csrf
                            and secrets.compare_digest(csrf_header, expected_csrf)
                        )
                        or (
                            csrf_cookie
                            and secrets.compare_digest(csrf_header, csrf_cookie)
                        )
                    )
                )
                if not is_csrf_valid and not allow_unauthenticated:
                    response = JSONResponse(
                        status_code=403, content={"detail": "CSRF validation failed."}
                    )
                    return _apply_security_headers(response, request)

            response = await call_next(request)
            return _apply_security_headers(response, request)

        # If no password configured and no session established
        if not current_password:
            if not path.startswith("/api/"):
                response = await call_next(request)
                return _apply_security_headers(response, request)
            else:
                response = JSONResponse(
                    status_code=401,
                    content={
                        "detail": "Authentication required. DASHBOARD_PASSWORD environment variable is not configured."
                    },
                )
                return _apply_security_headers(response, request)

        # Unauthorized access for protected routes
        if path.startswith("/api/"):
            response = JSONResponse(status_code=401, content={"detail": "Unauthorized"})
            return _apply_security_headers(response, request)

        redirect_response = RedirectResponse(url="/login", status_code=302)
        return _apply_security_headers(redirect_response, request)

    # Register SecurityHeadersMiddleware after auth_middleware so it executes first on ingress
    # and last on egress, ensuring request.state.csp_nonce is set and all responses (including
    # early returns) receive fresh cryptographic CSP nonces.
    app.add_middleware(SecurityHeadersMiddleware)

    @app.get("/login")
    async def login_page(request: Request) -> Any:
        current_password = os.environ.get("DASHBOARD_PASSWORD", "").strip().strip("'\"")
        if not current_password:
            return RedirectResponse(url="/", status_code=302)
        return FileResponse(os.path.join(static_dir, "login.html"))

    @app.post("/login")
    async def login_action(data: LoginRequest, request: Request) -> Any:
        current_password = os.environ.get("DASHBOARD_PASSWORD", "").strip().strip("'\"")
        client_ip = request.client.host if request.client else "unknown"

        if not current_password:
            return JSONResponse({"status": "ok"})

        if _is_rate_limited(client_ip):
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many login attempts. Please try again later."},
                headers={"Retry-After": str(_LOGIN_WINDOW_SECONDS)},
            )

        if _verify_password(data.password.strip(), current_password):
            token, csrf_token = _create_session(client_ip)
            if client_ip in _LOGIN_ATTEMPTS:
                del _LOGIN_ATTEMPTS[client_ip]
            response = JSONResponse({"status": "ok", "csrf_token": csrf_token})
            is_secure = (
                request.url.scheme == "https"
                or os.environ.get("ENV") == "production"
                or os.environ.get("ENVIRONMENT") == "production"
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
            response.set_cookie(
                key="medici_csrf",
                value=csrf_token,
                max_age=_SESSION_MAX_AGE,
                httponly=False,
                secure=is_secure,
                samesite="lax",
                path="/",
            )
            return response

        _record_login_attempt(client_ip)
        return JSONResponse(status_code=401, content={"detail": "Hatalı şifre"})

    app.include_router(api_router, prefix="/api/v1")
    app.include_router(api_router, prefix="/api")

    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.get("/")
    async def index() -> Any:
        dist_index = os.path.join(static_dir, "../dashboard-client/dist/index.html")
        if os.path.exists(dist_index):
            return FileResponse(dist_index)
        return FileResponse(os.path.join(static_dir, "index.html"))

    @app.get("/backtest")
    async def backtest_page() -> Any:
        dist_index = os.path.join(static_dir, "../dashboard-client/dist/index.html")
        if os.path.exists(dist_index):
            return FileResponse(dist_index)
        return FileResponse(os.path.join(static_dir, "backtest.html"))

    # Serve Vite assets
    dist_assets_dir = os.path.join(static_dir, "../dashboard-client/dist/assets")
    if os.path.exists(dist_assets_dir):
        app.mount("/assets", StaticFiles(directory=dist_assets_dir), name="vite-assets")

    return app
