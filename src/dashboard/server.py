import os
import secrets
import hashlib
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response, JSONResponse, RedirectResponse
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


def create_app(api_router, market_service=None, startup_callback=None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if market_service:
            import asyncio

            logger.info("Scheduling non-blocking market cache warm-up...")
            asyncio.create_task(asyncio.to_thread(market_service.warm_up_cache))
        if startup_callback:
            await startup_callback()
        yield

    app = FastAPI(title="Medici", version="1.0.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://localhost:8000",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:8000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    static_dir = os.path.join(os.path.dirname(__file__), "static")

    @app.middleware("http")
    async def auth_middleware(request: Request, call_next):
        current_password = os.environ.get("DASHBOARD_PASSWORD", "").strip().strip("'\"")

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

        # Check API Key
        api_key_header = request.headers.get("X-API-Key")
        if api_key_header and secrets.compare_digest(api_key_header, current_password):
            response = await call_next(request)
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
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

    @app.get("/login")
    async def login_page(request: Request):
        current_password = os.environ.get("DASHBOARD_PASSWORD", "").strip().strip("'\"")
        if not current_password:
            return RedirectResponse(url="/", status_code=302)
        return FileResponse(os.path.join(static_dir, "login.html"))

    @app.post("/login")
    async def login_action(data: LoginRequest):
        current_password = os.environ.get("DASHBOARD_PASSWORD", "").strip().strip("'\"")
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
                path="/",
            )
            return response

        return JSONResponse(status_code=401, content={"detail": "Hatalı şifre"})

    app.include_router(api_router, prefix="/api")

    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.get("/")
    async def index():
        dist_index = os.path.join(static_dir, "../dashboard-client/dist/index.html")
        if os.path.exists(dist_index):
            return FileResponse(dist_index)
        return FileResponse(os.path.join(static_dir, "index.html"))

    @app.get("/backtest")
    async def backtest_page():
        dist_index = os.path.join(static_dir, "../dashboard-client/dist/index.html")
        if os.path.exists(dist_index):
            return FileResponse(dist_index)
        return FileResponse(os.path.join(static_dir, "backtest.html"))

    # Serve Vite assets
    dist_assets_dir = os.path.join(static_dir, "../dashboard-client/dist/assets")
    if os.path.exists(dist_assets_dir):
        app.mount("/assets", StaticFiles(directory=dist_assets_dir), name="vite-assets")

    return app
