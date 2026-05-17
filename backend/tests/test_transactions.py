from sqlalchemy import select

from app.models import User


def test_signup_rolls_back_user_when_token_creation_fails(
    client,
    db_session_factory,
    monkeypatch,
):
    from app.features.auth import service

    def fail_token_creation(*args, **kwargs):
        raise RuntimeError("token failed")

    monkeypatch.setattr(service, "_create_user_token", fail_token_creation)

    response = client.post(
        "/api/auth/signup",
        json={
            "email": "rollback@example.com",
            "name": "Rollback",
            "password": "password123",
        },
    )

    assert response.status_code == 500
    with db_session_factory() as db:
        user = db.scalar(select(User).where(User.email == "rollback@example.com"))
        assert user is None


def test_request_id_header_and_error_body_match(client):
    response = client.get("/api/unknown", headers={"X-Request-ID": "test-request"})

    assert response.status_code == 404
    assert response.headers["x-request-id"] == "test-request"
    assert response.json()["requestId"] == "test-request"


def test_validation_errors_use_standard_shape(client):
    response = client.post("/api/auth/login", json={})

    assert response.status_code == 422
    assert response.json()["code"] == "validation.failed"
    assert response.json()["message"]
    assert response.json()["details"]
    assert response.json()["requestId"]
