from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import User, UserToken


def get_user_by_email(db: Session, email: str) -> User | None:
    statement = select(User).where(User.email == email)
    return db.scalar(statement)


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def create_user(
    db: Session,
    *,
    email: str,
    name: str,
    hashed_password: str,
) -> User:
    user = User(
        email=email,
        name=name,
        hashed_password=hashed_password,
    )
    db.add(user)
    db.flush()
    return user


def create_user_token(
    db: Session,
    *,
    user: User,
    purpose: str,
    token_hash: str,
    expires_at: datetime,
) -> UserToken:
    user_token = UserToken(
        user_id=user.id,
        purpose=purpose,
        token_hash=token_hash,
        expires_at=expires_at,
    )
    db.add(user_token)
    db.flush()
    return user_token


def get_valid_user_token(
    db: Session,
    *,
    purpose: str,
    token_hash: str,
) -> UserToken | None:
    statement = select(UserToken).where(
        UserToken.purpose == purpose,
        UserToken.token_hash == token_hash,
        UserToken.consumed_at.is_(None),
        UserToken.expires_at > datetime.now(timezone.utc),
    )
    return db.scalar(statement)


def consume_user_tokens(db: Session, *, user: User, purpose: str) -> None:
    statement = (
        update(UserToken)
        .where(
            UserToken.user_id == user.id,
            UserToken.purpose == purpose,
            UserToken.consumed_at.is_(None),
        )
        .values(consumed_at=datetime.now(timezone.utc))
    )
    db.execute(statement)


def mark_user_email_verified(db: Session, user: User) -> User:
    user.email_verified_at = datetime.now(timezone.utc)
    user.token_version += 1
    db.flush()
    return user


def update_user_password(db: Session, user: User, hashed_password: str) -> User:
    user.hashed_password = hashed_password
    user.token_version += 1
    db.flush()
    return user
