import os
import secrets
import base64
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response

try:
    from dotenv import load_dotenv, find_dotenv
    load_dotenv(find_dotenv(usecwd=True))
except Exception:
    pass

logger = logging.getLogger(__name__)


def create_app(api_router, market_service=None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if market_service:
            logger.info("Warming up market cache...")
            try:
                market_service.warm_up_cache()
                logger.info("Market cache warm-up complete.")
            except Exception as e:
                logger.warning(f"Cache warm-up partially failed: {e}")
        yield

    app = FastAPI(title='Investment Tracker', version='1.0.0', lifespan=lifespan)

    @app.middleware("http")
    async def security_middleware(request: Request, call_next):
        # Dynamically check password from environment (with fallback dotenv search)
        current_password = os.environ.get('DASHBOARD_PASSWORD', '').strip().strip("'\"")

        if current_password:
            auth = request.headers.get("Authorization")
            if auth and auth.startswith("Basic "):
                try:
                    decoded = base64.b64decode(auth[6:]).decode('utf-8', errors='ignore')
                    if ":" in decoded:
                        username, password = decoded.split(":", 1)
                        u = username.strip()
                        p = password.strip()
                        # Accept if password is match OR if user entered password in username field
                        if secrets.compare_digest(p, current_password) or secrets.compare_digest(u, current_password):
                            response = await call_next(request)
                            response.headers["X-Content-Type-Options"] = "nosniff"
                            response.headers["X-Frame-Options"] = "DENY"
                            response.headers["X-XSS-Protection"] = "1; mode=block"
                            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
                            return response
                except Exception as e:
                    logger.warning(f"Auth decode error: {e}")

            return Response(
                status_code=401,
                headers={"WWW-Authenticate": 'Basic realm="Investment Tracker"'},
                content="Unauthorized"
            )

        response = await call_next(request)

        # 2. Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        return response

    app.include_router(api_router, prefix='/api')

    static_dir = os.path.join(os.path.dirname(__file__), 'static')
    app.mount('/static', StaticFiles(directory=static_dir), name='static')

    @app.get('/')
    async def index():
        return FileResponse(os.path.join(static_dir, 'index.html'))

    return app
