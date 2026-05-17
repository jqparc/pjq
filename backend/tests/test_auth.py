from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse

import pytest

from app.core import email as email_module
from app.features.auth import repository


def signup_payload(email: str = "user@example.com") -> dict[str, str]:
    return {
        "email": email,
        "name": "Alice",
        "password": "password123",
    }


def signup(client, email: str = "user@example.com"):
    return client.post("/api/auth/signup", json=signup_payload(email))


def mark_user_verified(db_session_factory, email: str = "user@example.com") -> None:
    with db_session_factory() as db:
        user = repository.get_user_by_email(db, email)
        assert user is not None
        user.email_verified_at = datetime.now(timezone.utc)
        db.commit()


def signup_verified(client, db_session_factory, email: str = "user@example.com"):
    response = signup(client, email)
    assert response.status_code == 201
    mark_user_verified(db_session_factory, email)
    return response


def login(client, email: str = "user@example.com", password: str = "password123"):
    return client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )


def csrf_headers(client) -> dict[str, str]:
    csrf_token = client.cookies.get("csrf_token")
    assert csrf_token
    return {"X-CSRF-Token": csrf_token}


def extract_token_from_last_email(sent_emails, expected_path: str) -> str:
    assert sent_emails
    for line in sent_emails[-1]["body"].splitlines():
        if expected_path in line:
            token = parse_qs(urlparse(line.strip()).query).get("token", [None])[0]
            assert token
            return token
    raise AssertionError(f"No token URL containing {expected_path} was sent.")


@pytest.fixture()
def sent_emails(monkeypatch):
    messages = []

    def fake_send_email(*, to: str, subject: str, body: str) -> None:
        messages.append({"to": to, "subject": subject, "body": body})

    monkeypatch.setattr(email_module, "send_email", fake_send_email)
    return messages


def test_signup_creates_unverified_user_and_sends_verification_email(
    client,
    sent_emails,
):
    response = client.post(
        "/api/auth/signup",
        json={
            "email": " User@Example.com ",
            "name": " Alice ",
            "password": "password123",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "user@example.com"
    assert data["name"] == "Alice"
    assert data["email_verified"] is False
    assert data["email_verified_at"] is None
    assert "hashed_password" not in data
    assert sent_emails[-1]["to"] == "user@example.com"
    assert "/verify-email?token=" in sent_emails[-1]["body"]


def test_signup_still_succeeds_when_verification_email_fails(
    client,
    db_session_factory,
    monkeypatch,
):
    def raise_email_error(*, to: str, subject: str, body: str) -> None:
        raise OSError("smtp unavailable")

    monkeypatch.setattr(email_module, "send_email", raise_email_error)

    response = client.post("/api/auth/signup", json=signup_payload())

    assert response.status_code == 201
    with db_session_factory() as db:
        user = repository.get_user_by_email(db, "user@example.com")
        assert user is not None
        assert user.email_verified_at is None


def test_signup_rejects_duplicate_email(client):
    payload = signup_payload()

    assert client.post("/api/auth/signup", json=payload).status_code == 201

    response = client.post("/api/auth/signup", json=payload)

    assert response.status_code == 409
    assert response.json()["code"] == "auth.email_registered"
    assert response.json()["message"] == "Email is already registered."


def test_signup_rejects_password_over_bcrypt_byte_limit(client):
    response = client.post(
        "/api/auth/signup",
        json={
            "email": "user@example.com",
            "name": "Alice",
            "password": "a" * 73,
        },
    )

    assert response.status_code == 422


def test_login_rejects_unverified_email(client):
    assert signup(client).status_code == 201

    response = login(client)

    assert response.status_code == 403
    assert response.json()["code"] == "auth.email_verification_required"
    assert response.json()["message"] == "Email verification required."


def test_verify_email_allows_login(client, sent_emails):
    assert signup(client).status_code == 201
    token = extract_token_from_last_email(sent_emails, "/verify-email")

    verify_response = client.post("/api/auth/verify-email", json={"token": token})
    login_response = login(client)

    assert verify_response.status_code == 200
    assert verify_response.json()["message"] == "Email verified."
    assert login_response.status_code == 200


def test_resend_verification_sends_generic_response(client, sent_emails):
    assert signup(client).status_code == 201

    response = client.post(
        "/api/auth/resend-verification",
        json={"email": "user@example.com"},
    )

    assert response.status_code == 202
    assert response.json()["message"]
    assert len(sent_emails) == 2
    assert "/verify-email?token=" in sent_emails[-1]["body"]


def test_login_sets_auth_cookies(client, db_session_factory):
    signup_verified(client, db_session_factory)

    response = login(client)

    assert response.status_code == 200
    data = response.json()
    assert data["user"]["email"] == "user@example.com"
    assert "access_token" not in data

    set_cookie_header = response.headers.get("set-cookie", "")
    assert "access_token=" in set_cookie_header
    assert "HttpOnly" in set_cookie_header
    assert "csrf_token=" in set_cookie_header


def test_login_rejects_invalid_password(client, db_session_factory):
    signup_verified(client, db_session_factory)

    response = login(client, password="wrong-password")

    assert response.status_code == 401


def test_login_rate_limit_returns_429(client, db_session_factory):
    signup_verified(client, db_session_factory)

    for _ in range(5):
        response = login(client, password="wrong-password")
        assert response.status_code == 401

    response = login(client, password="wrong-password")

    assert response.status_code == 429
    assert response.headers["retry-after"]


def test_login_ip_rate_limit_returns_429_across_different_emails(client):
    for index in range(5):
        response = login(
            client,
            email=f"unknown{index}@example.com",
            password="wrong-password",
        )
        assert response.status_code == 401

    response = login(
        client,
        email="another@example.com",
        password="wrong-password",
    )

    assert response.status_code == 429
    assert response.headers["retry-after"]


def test_signup_rate_limit_returns_429(client):
    for index in range(5):
        response = client.post(
            "/api/auth/signup",
            json=signup_payload(email=f"user{index}@example.com"),
        )
        assert response.status_code == 201

    response = client.post(
        "/api/auth/signup",
        json=signup_payload(email="blocked@example.com"),
    )

    assert response.status_code == 429
    assert response.headers["retry-after"]


def test_me_returns_current_user_with_auth_cookie(client, db_session_factory):
    signup_verified(client, db_session_factory)
    assert login(client).status_code == 200

    response = client.get("/api/auth/me")

    assert response.status_code == 200
    assert response.json()["email"] == "user@example.com"


def test_logout_requires_csrf_token(client, db_session_factory):
    signup_verified(client, db_session_factory)
    assert login(client).status_code == 200

    response = client.post("/api/auth/logout")

    assert response.status_code == 403


def test_logout_rejects_invalid_csrf_token(client, db_session_factory):
    signup_verified(client, db_session_factory)
    assert login(client).status_code == 200

    response = client.post(
        "/api/auth/logout",
        headers={"X-CSRF-Token": "wrong-token"},
    )

    assert response.status_code == 403


def test_logout_clears_auth_cookies(client, db_session_factory):
    signup_verified(client, db_session_factory)
    assert login(client).status_code == 200

    response = client.post("/api/auth/logout", headers=csrf_headers(client))

    assert response.status_code == 204
    set_cookie_header = response.headers.get("set-cookie", "")
    assert "access_token=" in set_cookie_header
    assert "csrf_token=" in set_cookie_header


def test_me_rejects_missing_token(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_me_rejects_invalid_token(client):
    client.cookies.set("access_token", "not-a-valid-token")
    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_me_rejects_authorization_header_without_auth_cookie(client):
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer not-a-valid-token"},
    )

    assert response.status_code == 401


def test_me_ignores_authorization_header_when_auth_cookie_is_valid(
    client,
    db_session_factory,
):
    signup_verified(client, db_session_factory)
    assert login(client).status_code == 200

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer not-a-valid-token"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == "user@example.com"


def test_me_rejects_inactive_user(client, db_session_factory):
    signup_verified(client, db_session_factory)
    assert login(client).status_code == 200

    with db_session_factory() as db:
        user = repository.get_user_by_email(db, "user@example.com")
        assert user is not None
        user.is_active = False
        db.commit()

    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_me_rejects_stale_token_version(client, db_session_factory):
    signup_verified(client, db_session_factory)
    assert login(client).status_code == 200

    with db_session_factory() as db:
        user = repository.get_user_by_email(db, "user@example.com")
        assert user is not None
        user.token_version += 1
        db.commit()

    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_change_password_requires_csrf(client, db_session_factory):
    signup_verified(client, db_session_factory)
    assert login(client).status_code == 200

    response = client.post(
        "/api/auth/password",
        json={
            "current_password": "password123",
            "new_password": "new-password123",
        },
    )

    assert response.status_code == 403


def test_change_password_updates_password_and_invalidates_session(
    client,
    db_session_factory,
):
    signup_verified(client, db_session_factory)
    assert login(client).status_code == 200

    response = client.post(
        "/api/auth/password",
        json={
            "current_password": "password123",
            "new_password": "new-password123",
        },
        headers=csrf_headers(client),
    )

    assert response.status_code == 204
    assert login(client, password="password123").status_code == 401
    assert login(client, password="new-password123").status_code == 200


def test_change_password_rejects_wrong_current_password(client, db_session_factory):
    signup_verified(client, db_session_factory)
    assert login(client).status_code == 200

    response = client.post(
        "/api/auth/password",
        json={
            "current_password": "wrong-password",
            "new_password": "new-password123",
        },
        headers=csrf_headers(client),
    )

    assert response.status_code == 400


def test_password_reset_request_sends_generic_response_and_email(
    client,
    db_session_factory,
    sent_emails,
):
    signup_verified(client, db_session_factory)

    response = client.post(
        "/api/auth/password-reset/request",
        json={"email": "user@example.com"},
    )

    assert response.status_code == 202
    assert response.json()["message"]
    assert sent_emails[-1]["to"] == "user@example.com"
    assert "/reset-password?token=" in sent_emails[-1]["body"]


def test_password_reset_request_still_returns_generic_response_when_email_fails(
    client,
    db_session_factory,
    monkeypatch,
):
    signup_verified(client, db_session_factory)

    def raise_email_error(*, to: str, subject: str, body: str) -> None:
        raise OSError("smtp unavailable")

    monkeypatch.setattr(email_module, "send_email", raise_email_error)

    response = client.post(
        "/api/auth/password-reset/request",
        json={"email": "user@example.com"},
    )

    assert response.status_code == 202
    assert response.json()["message"]


def test_password_reset_confirm_updates_password(
    client,
    db_session_factory,
    sent_emails,
):
    signup_verified(client, db_session_factory)
    assert login(client).status_code == 200
    client.post("/api/auth/password-reset/request", json={"email": "user@example.com"})
    token = extract_token_from_last_email(sent_emails, "/reset-password")

    response = client.post(
        "/api/auth/password-reset/confirm",
        json={
            "token": token,
            "password": "reset-password123",
        },
    )

    assert response.status_code == 200
    assert client.get("/api/auth/me").status_code == 401
    assert login(client, password="password123").status_code == 401
    assert login(client, password="reset-password123").status_code == 200


def test_password_reset_confirm_invalidates_other_reset_tokens(
    client,
    db_session_factory,
    sent_emails,
):
    signup_verified(client, db_session_factory)
    client.post("/api/auth/password-reset/request", json={"email": "user@example.com"})
    first_token = extract_token_from_last_email(sent_emails, "/reset-password")
    client.post("/api/auth/password-reset/request", json={"email": "user@example.com"})
    second_token = extract_token_from_last_email(sent_emails, "/reset-password")

    first_response = client.post(
        "/api/auth/password-reset/confirm",
        json={
            "token": first_token,
            "password": "reset-password123",
        },
    )
    second_response = client.post(
        "/api/auth/password-reset/confirm",
        json={
            "token": second_token,
            "password": "another-password123",
        },
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 400


def test_password_reset_confirm_rejects_invalid_token(client):
    response = client.post(
        "/api/auth/password-reset/confirm",
        json={
            "token": "invalid-token-value-that-is-long-enough",
            "password": "reset-password123",
        },
    )

    assert response.status_code == 400


def test_password_reset_request_for_unknown_email_is_generic(client, sent_emails):
    response = client.post(
        "/api/auth/password-reset/request",
        json={"email": "unknown@example.com"},
    )

    assert response.status_code == 202
    assert response.json()["message"]
    assert sent_emails == []
