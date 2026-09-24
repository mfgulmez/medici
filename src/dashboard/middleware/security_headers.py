import os
import secrets
from collections.abc import Callable
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


def build_csp_header(nonce: str | None = None) -> str:
    """Builds the Content-Security-Policy directive string.

    Includes allowances for Vite dev servers and WebSockets during development.
    When a cryptographic nonce is provided, enforces 'nonce-{nonce}' and removes 'unsafe-inline'
    from script-src.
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

    script_src = (
        f"script-src 'self' 'nonce-{nonce}' https://browser.sentry-cdn.com"
        if nonce
        else "script-src 'self' 'unsafe-inline' https://browser.sentry-cdn.com"
    )

    sentry_report_uri = os.environ.get(
        "SENTRY_CSP_REPORT_URI",
        "https://o0.ingest.sentry.io/api/000000/security/?sentry_key=000000",
    )

    directives = [
        "default-src 'self'",
        script_src,
        "style-src 'self' 'unsafe-inline'",  # Retained for Tailwind v4 / Radix / Framer Motion
        "font-src 'self' data:",             # Self-hosted fonts; Google Fonts CDN purged
        "img-src 'self' data: https:",
        f"connect-src {' '.join(connect_sources)}",
        "frame-ancestors 'none'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        f"report-uri {sentry_report_uri}",
    ]
    return "; ".join(directives)


def get_security_headers(nonce: str | None = None) -> dict[str, str]:
    """Returns the current standard defense-in-depth security headers."""
    return {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "X-XSS-Protection": "1; mode=block",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        "Strict-Transport-Security": "max-age=63072000; includeSubDomains; preload",
        "Content-Security-Policy": build_csp_header(nonce),
    }


# Static alias for backwards-compatibility / static handler references
SECURITY_HEADERS = get_security_headers()


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """ASGI middleware injecting strict defense-in-depth security headers.

    Applies Content-Security-Policy with cryptographic nonce, HSTS, frame options,
    and permissions policies consistently across all standard responses, static files,
    and exceptions.
    """

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Any]
    ) -> Response:
        nonce = secrets.token_urlsafe(16)
        request.state.csp_nonce = nonce

        response: Response = await call_next(request)
        headers = get_security_headers(nonce=nonce)
        for header, value in headers.items():
            response.headers[header] = value
        return response
