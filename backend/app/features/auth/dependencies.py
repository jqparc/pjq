from fastapi import Cookie, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import TokenDecodeError, decode_access_token
from app.db.session import get_db
from app.features.auth import repository
from app.models.user import User


def get_current_user(
    request: Request,
    access_token_cookie: str | None = Cookie(
        default=None,
        alias=settings.access_token_cookie_name,
    ),
    db: Session = Depends(get_db),
) -> User:
    credentials_exception = AppError(
        code="auth.required",
        message="Authentication required.",
        status_code=status.HTTP_401_UNAUTHORIZED,
    )

    if not access_token_cookie:
        raise credentials_exception

    try:
        claims = decode_access_token(access_token_cookie)
        user_id = int(claims.subject)
    except (TokenDecodeError, ValueError) as exc:
        raise credentials_exception from exc

    user = repository.get_user_by_id(db, user_id)
    if (
        user is None
        or not user.is_active
        or user.token_version != claims.token_version
    ):
        raise credentials_exception

    request.state.user_id = user.id
    return user
