from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from app.db.base import Base


def initialize_database(bind: Engine) -> None:
    Base.metadata.create_all(bind=bind)
    if bind.dialect.name == "sqlite":
        _ensure_sqlite_user_columns(bind)


def _ensure_sqlite_user_columns(bind: Engine) -> None:
    inspector = inspect(bind)
    if "users" not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns("users")}
    statements = []
    if "email_verified_at" not in columns:
        statements.append("ALTER TABLE users ADD COLUMN email_verified_at DATETIME")
    if "is_active" not in columns:
        statements.append(
            "ALTER TABLE users ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT 1"
        )
    if "token_version" not in columns:
        statements.append(
            "ALTER TABLE users ADD COLUMN token_version INTEGER NOT NULL DEFAULT 0"
        )

    if not statements:
        return

    with bind.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))
