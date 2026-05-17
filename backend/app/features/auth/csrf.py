from hmac import compare_digest

from fastapi import Cookie, Header, Request, status

from app.core.config import settings
from app.core.errors import AppError


SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}


def verify_csrf_token(
    csrf_cookie: str | None = Cookie(
        default=None,
        alias=settings.csrf_token_cookie_name,
    ),
    csrf_header: str | None = Header(
        default=None,
        alias=settings.csrf_header_name,
    ),
) -> None:
    if not csrf_cookie or not csrf_header:
        raise _csrf_exception()

    if not compare_digest(csrf_cookie, csrf_header):
        raise _csrf_exception()


def require_csrf_for_unsafe_methods(
    request: Request,
    csrf_cookie: str | None = Cookie(
        default=None,
        alias=settings.csrf_token_cookie_name,
    ),
    csrf_header: str | None = Header(
        default=None,
        alias=settings.csrf_header_name,
    ),
) -> None:
    if request.method.upper() in SAFE_METHODS:
        return

    verify_csrf_token(csrf_cookie=csrf_cookie, csrf_header=csrf_header)


def _csrf_exception() -> AppError:
    return AppError(
        code="security.csrf_failed",
        message="CSRF token validation failed.",
        status_code=status.HTTP_403_FORBIDDEN,
    )
