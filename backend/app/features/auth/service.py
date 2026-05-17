import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import email
from app.core.config import settings
from app.core.security import create_secure_token, hash_password, hash_token
from app.core.security import verify_password
from app.db.transaction import transaction
from app.features.auth import repository
from app.features.auth.schemas import UserCreate
from app.models.user import User


EMAIL_VERIFICATION_PURPOSE = "email_verification"
PASSWORD_RESET_PURPOSE = "password_reset"
logger = logging.getLogger(__name__)


class EmailAlreadyRegisteredError(Exception):
    pass


class EmailNotVerifiedError(Exception):
    pass


class InvalidAuthTokenError(Exception):
    pass


class InvalidCurrentPasswordError(Exception):
    pass


def signup_user(db: Session, payload: UserCreate) -> User:
    if repository.get_user_by_email(db, payload.email):
        raise EmailAlreadyRegisteredError

    try:
        with transaction(db):
            user = repository.create_user(
                db,
                email=payload.email,
                name=payload.name,
                hashed_password=hash_password(payload.password),
            )
            raw_token = _create_user_token(
                db,
                user=user,
                purpose=EMAIL_VERIFICATION_PURPOSE,
                expires_in_minutes=settings.email_verification_token_expire_minutes,
            )
    except IntegrityError as exc:
        raise EmailAlreadyRegisteredError from exc

    _send_email_verification(user.email, raw_token)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    user = repository.get_user_by_email(db, email)
    if user is None or not verify_password(password, user.hashed_password):
        return None
    if user.email_verified_at is None:
        raise EmailNotVerifiedError
    if not user.is_active:
        return None

    return user


def send_email_verification(db: Session, user: User) -> None:
    if user.email_verified_at is not None:
        return

    with transaction(db):
        raw_token = _create_user_token(
            db,
            user=user,
            purpose=EMAIL_VERIFICATION_PURPOSE,
            expires_in_minutes=settings.email_verification_token_expire_minutes,
        )

    _send_email_verification(user.email, raw_token)


def _send_email_verification(email_address: str, raw_token: str) -> None:
    verify_url = f"{settings.app_base_url}/verify-email?token={raw_token}"
    _send_email_safely(
        to=email_address,
        subject="Verify your email",
        body=(
            "Welcome.\n\n"
            "Please verify your email address with this link:\n"
            f"{verify_url}\n\n"
            "If you did not sign up, you can ignore this email."
        ),
    )


def resend_email_verification(db: Session, email_address: str) -> None:
    user = repository.get_user_by_email(db, email_address)
    if user is None or not user.is_active or user.email_verified_at is not None:
        return

    send_email_verification(db, user)


def verify_email(db: Session, token: str) -> User:
    with transaction(db):
        user_token = _get_valid_token(
            db,
            purpose=EMAIL_VERIFICATION_PURPOSE,
            token=token,
        )
        if user_token is None:
            raise InvalidAuthTokenError

        user = repository.get_user_by_id(db, user_token.user_id)
        if user is None or not user.is_active:
            raise InvalidAuthTokenError

        if user.email_verified_at is None:
            repository.mark_user_email_verified(db, user)
        repository.consume_user_tokens(
            db,
            user=user,
            purpose=EMAIL_VERIFICATION_PURPOSE,
        )
    return user


def request_password_reset(db: Session, email_address: str) -> None:
    user = repository.get_user_by_email(db, email_address)
    if user is None or not user.is_active or user.email_verified_at is None:
        return

    with transaction(db):
        raw_token = _create_user_token(
            db,
            user=user,
            purpose=PASSWORD_RESET_PURPOSE,
            expires_in_minutes=settings.password_reset_token_expire_minutes,
        )

    reset_url = f"{settings.app_base_url}/reset-password?token={raw_token}"
    _send_email_safely(
        to=user.email,
        subject="Reset your password",
        body=(
            "A password reset was requested for your account.\n\n"
            "Use this link to set a new password:\n"
            f"{reset_url}\n\n"
            "If you did not request this, you can ignore this email."
        ),
    )


def reset_password(db: Session, token: str, new_password: str) -> User:
    with transaction(db):
        user_token = _get_valid_token(
            db,
            purpose=PASSWORD_RESET_PURPOSE,
            token=token,
        )
        if user_token is None:
            raise InvalidAuthTokenError

        user = repository.get_user_by_id(db, user_token.user_id)
        if user is None or not user.is_active or user.email_verified_at is None:
            raise InvalidAuthTokenError

        repository.update_user_password(db, user, hash_password(new_password))
        repository.consume_user_tokens(
            db,
            user=user,
            purpose=PASSWORD_RESET_PURPOSE,
        )
    return user


def change_password(
    db: Session,
    user: User,
    *,
    current_password: str,
    new_password: str,
) -> User:
    if not verify_password(current_password, user.hashed_password):
        raise InvalidCurrentPasswordError

    with transaction(db):
        updated_user = repository.update_user_password(
            db,
            user,
            hash_password(new_password),
        )
        repository.consume_user_tokens(
            db,
            user=updated_user,
            purpose=PASSWORD_RESET_PURPOSE,
        )
    return updated_user


def _create_user_token(
    db: Session,
    *,
    user: User,
    purpose: str,
    expires_in_minutes: int,
) -> str:
    raw_token = create_secure_token()
    repository.create_user_token(
        db,
        user=user,
        purpose=purpose,
        token_hash=hash_token(raw_token),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=expires_in_minutes),
    )
    return raw_token


def _get_valid_token(db: Session, *, purpose: str, token: str):
    return repository.get_valid_user_token(
        db,
        purpose=purpose,
        token_hash=hash_token(token),
    )


def _send_email_safely(*, to: str, subject: str, body: str) -> None:
    try:
        email.send_email(to=to, subject=subject, body=body)
    except Exception:
        logger.exception("Failed to send auth email to %s.", to)
