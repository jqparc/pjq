from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256

import bcrypt
from secrets import token_urlsafe
from jose import JWTError, jwt

from app.core.config import settings


BCRYPT_MAX_PASSWORD_BYTES = 72


class TokenDecodeError(Exception):
    pass


@dataclass(frozen=True)
class AccessTokenClaims:
    subject: str
    token_version: int


def hash_password(password: str) -> str:
    password_bytes = _get_bcrypt_password_bytes(password)
    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        password_bytes = _get_bcrypt_password_bytes(plain_password)
        hashed_password_bytes = hashed_password.encode("utf-8")
        return bcrypt.checkpw(password_bytes, hashed_password_bytes)
    except ValueError:
        return False


def create_csrf_token() -> str:
    return token_urlsafe(32)


def create_secure_token() -> str:
    return token_urlsafe(32)


def hash_token(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


def _get_bcrypt_password_bytes(password: str) -> bytes:
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > BCRYPT_MAX_PASSWORD_BYTES:
        raise ValueError("Password cannot be longer than 72 bytes.")

    return password_bytes


def create_access_token(*, subject: str, token_version: int) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    payload = {
        "sub": subject,
        "token_version": token_version,
        "exp": expires_at,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> AccessTokenClaims:
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
        )
    except JWTError as exc:
        raise TokenDecodeError from exc

    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        raise TokenDecodeError

    token_version = payload.get("token_version")
    if not isinstance(token_version, int) or token_version < 0:
        raise TokenDecodeError

    return AccessTokenClaims(subject=subject, token_version=token_version)
