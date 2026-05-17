from fastapi import Request, status

from app.core.config import settings
from app.core.errors import AppError
from app.core.rate_limit import RateLimitExceededError, rate_limiter


def enforce_signup_rate_limit(request: Request, email: str) -> None:
    if not settings.auth_rate_limit_enabled:
        return

    client_ip = _get_client_ip(request)
    _hit_or_raise(
        f"auth:signup:ip:{client_ip}",
        max_attempts=settings.signup_rate_limit_max_attempts,
    )
    _hit_or_raise(
        f"auth:signup:identity:{client_ip}:{email}",
        max_attempts=settings.signup_rate_limit_max_attempts,
    )


def enforce_login_rate_limit(request: Request, email: str) -> None:
    if not settings.auth_rate_limit_enabled:
        return

    client_ip = _get_client_ip(request)
    _hit_or_raise(
        f"auth:login:ip:{client_ip}",
        max_attempts=settings.login_rate_limit_max_attempts,
    )
    _hit_or_raise(
        f"auth:login:identity:{client_ip}:{email}",
        max_attempts=settings.login_rate_limit_max_attempts,
    )


def _hit_or_raise(key: str, *, max_attempts: int) -> None:
    try:
        rate_limiter.hit(
            key,
            max_attempts=max_attempts,
            window_seconds=settings.auth_rate_limit_window_seconds,
        )
    except RateLimitExceededError as exc:
        raise AppError(
            code="rate_limit.too_many_requests",
            message="요청이 너무 많습니다. 잠시 후 다시 시도해 주세요.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            headers={"Retry-After": str(exc.retry_after_seconds)},
        ) from exc


def _get_client_ip(request: Request) -> str:
    if request.client is None:
        return "unknown"

    return request.client.host
