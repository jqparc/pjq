from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.pool import StaticPool

from main import create_app


def test_spa_routes_return_index_html(client):
    for path in ["/", "/signup", "/login", "/assets", "/assets/stocks", "/missing"]:
        response = client.get(path)

        assert response.status_code == 200
        assert '<main id="app"' in response.text


def test_unknown_api_route_returns_404(client):
    response = client.get("/api/unknown")

    assert response.status_code == 404
    assert response.json()["code"] == "api.not_found"
    assert response.json()["message"] == "API route not found"
    assert response.json()["requestId"]
    assert response.headers["x-request-id"] == response.json()["requestId"]


def test_security_headers_are_applied(client):
    response = client.get("/")

    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "default-src 'self'" in response.headers["content-security-policy"]


def test_lifespan_initializes_database_schema():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    app = create_app(db_engine=engine)

    try:
        with TestClient(app):
            tables = inspect(engine).get_table_names()
            columns = {
                column["name"] for column in inspect(engine).get_columns("users")
            }

        assert "user_tokens" in tables
        assert {"email_verified_at", "is_active", "token_version"}.issubset(columns)
    finally:
        engine.dispose()


def test_lifespan_adds_auth_columns_to_existing_sqlite_user_table():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY,
                    email VARCHAR(255) NOT NULL UNIQUE,
                    name VARCHAR(80) NOT NULL,
                    hashed_password VARCHAR(255) NOT NULL,
                    created_at DATETIME
                )
                """
            )
        )

    app = create_app(db_engine=engine)

    try:
        with TestClient(app):
            columns = {
                column["name"] for column in inspect(engine).get_columns("users")
            }

        assert {"email_verified_at", "is_active", "token_version"}.issubset(columns)
    finally:
        engine.dispose()
