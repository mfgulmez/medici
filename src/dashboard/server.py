import os
import secrets
import hashlib
import logging
import socket

# Prevent infinite network hangs (e.g. from pytefas or external APIs)
socket.setdefaulttimeout(15.0)

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response, JSONResponse, RedirectResponse, HTMLResponse
from pydantic import BaseModel

try:
    from dotenv import load_dotenv, find_dotenv
    load_dotenv(find_dotenv(usecwd=True))
except Exception:
    pass

logger = logging.getLogger(__name__)


class LoginRequest(BaseModel):
    password: str


def get_expected_token(password: str) -> str:
    """Generate deterministic session token from dashboard password."""
    return hashlib.sha256(f"{password}_medici_salt_2026".encode()).hexdigest()


def create_app(api_router, market_service=None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # PythonAnywhere ücretsiz sürümünde Threading ve arka plan işlemleri 
        # (background workers) WSGI sürecini kilitleyip (deadlock) 502 hatasına yol açar.
        # Bu yüzden zamanlayıcıyı devre dışı bırakıyoruz. (Oracle Cloud'da aktif edeceğiz)
        yield

    app = FastAPI(title='Investment Tracker', version='1.0.0', lifespan=lifespan)

    static_dir = os.path.join(os.path.dirname(__file__), 'static')

    @app.middleware("http")
    async def auth_middleware(request: Request, call_next):
        current_password = os.environ.get('DASHBOARD_PASSWORD', '').strip().strip("'\"")

        # If no password set, bypass authentication completely
        if not current_password:
            response = await call_next(request)
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            return response

        path = request.url.path

        # Allow login endpoints and static assets without auth
        if path in ("/login", "/favicon.ico") or path.startswith("/static/"):
            response = await call_next(request)
            return response

        # Check session cookie
        session_token = request.cookies.get("medici_session")
        expected_token = get_expected_token(current_password)

        if session_token and secrets.compare_digest(session_token, expected_token):
            response = await call_next(request)
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            return response

        # Unauthorized access
        if path.startswith("/api/"):
            return JSONResponse(status_code=401, content={"detail": "Unauthorized"})

        return RedirectResponse(url="/login", status_code=302)

    with open(os.path.join(static_dir, 'login.html'), 'r', encoding='utf-8') as f:
        LOGIN_HTML_CONTENT = f.read()
        
    with open(os.path.join(static_dir, 'index.html'), 'r', encoding='utf-8') as f:
        INDEX_HTML_CONTENT = f.read()

    @app.get('/login')
    async def login_page(request: Request):
        current_password = os.environ.get('DASHBOARD_PASSWORD', '').strip().strip("'\"")
        if not current_password:
            return RedirectResponse(url="/", status_code=302)
        return HTMLResponse(content=LOGIN_HTML_CONTENT)

    @app.post('/login')
    async def login_action(data: LoginRequest):
        current_password = os.environ.get('DASHBOARD_PASSWORD', '').strip().strip("'\"")
        if not current_password:
            return JSONResponse({"status": "ok"})

        if secrets.compare_digest(data.password.strip(), current_password):
            token = get_expected_token(current_password)
            response = JSONResponse({"status": "ok"})
            response.set_cookie(
                key="medici_session",
                value=token,
                max_age=30 * 86400,  # 30 days
                httponly=True,
                samesite="lax",
                path="/"
            )
            return response

        return JSONResponse(status_code=401, content={"detail": "Hatalı şifre"})

    app.include_router(api_router, prefix='/api')

    app.mount('/static', StaticFiles(directory=static_dir), name='static')

    @app.get('/')
    async def index():
        return HTMLResponse(content=INDEX_HTML_CONTENT)

    return app
