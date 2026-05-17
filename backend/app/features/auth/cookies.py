from fastapi import Response

from app.core.config import settings


def set_auth_cookies(
    response: Response,
    *,
    access_token: str,
    csrf_token: str,
) -> None:
    max_age = settings.access_token_expire_minutes * 60

    response.set_cookie(
        key=settings.access_token_cookie_name,
        value=access_token,
        max_age=max_age,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )
    response.set_cookie(
        key=settings.csrf_token_cookie_name,
        value=csrf_token,
        max_age=max_age,
        httponly=False,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )


def clear_auth_cookies(response: Response) -> None:
    for cookie_name in (
        settings.access_token_cookie_name,
        settings.csrf_token_cookie_name,
    ):
        response.delete_cookie(
            key=cookie_name,
            secure=settings.cookie_secure,
            samesite=settings.cookie_samesite,
            path="/",
        )
