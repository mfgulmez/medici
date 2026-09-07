import os
from collections.abc import Callable
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


def build_csp_header() -> str:
    """Builds the Content-Security-Policy directive string.

    Includes allowances for Vite dev servers and WebSockets during development.
    """
    env = os.environ.get("ENVIRONMENT", "").lower()
    is_dev = (
        env in ("development", "dev", "local")
        or os.environ.get("VITE_DEV_MODE") == "true"
    )

    connect_sources = [
        "'self'",
        "https://*.sentry.io",
        "https://api.medici.investments",
    ]
    if is_dev:
        connect_sources.extend(
            [
                "ws://localhost:*",
                "ws://127.0.0.1:*",
                "http://localhost:*",
                "http://127.0.0.1:*",
            ]
        )

    directives = [
        "default-src 'self'",
        "script-src 'self' 'unsafe-inline' https://browser.sentry-cdn.com",
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
        "font-src 'self' https://fonts.gstatic.com data:",
        "img-src 'self' data: https:",
        f"connect-src {' '.join(connect_sources)}",
        "frame-ancestors 'none'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
    ]
    return "; ".join(directives)


def get_security_headers() -> dict[str, str]:
    """Returns the current standard defense-in-depth security headers."""
    return {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "X-XSS-Protection": "1; mode=block",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        "Strict-Transport-Security": "max-age=63072000; includeSubDomains; preload",
        "Content-Security-Policy": build_csp_header(),
    }


# Static alias for backwards-compatibility / static handler references
SECURITY_HEADERS = get_security_headers()


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """ASGI middleware injecting strict defense-in-depth security headers.

    Applies Content-Security-Policy, HSTS, frame options, and permissions policies
    consistently across all standard responses, static files, and exceptions.
    """

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Any]
    ) -> Response:
        response: Response = await call_next(request)
        headers = get_security_headers()
        for header, value in headers.items():
            response.headers[header] = value
        return response
