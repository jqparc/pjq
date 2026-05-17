from app.core.config import DEFAULT_DATABASE_URL, DEFAULT_SECRET_KEY, Settings


def make_settings(**overrides) -> Settings:
    values = {
        "database_url": "postgresql://user:pass@example.com/app",
        "secret_key": "a-production-grade-secret-key",
        "access_token_expire_minutes": 1440,
        "algorithm": "HS256",
        "app_base_url": "https://example.com",
        "app_env": "production",
        "cors_origins": ["https://example.com"],
        "trusted_hosts": ["example.com"],
        "force_https": True,
        "security_headers_enabled": True,
        "access_token_cookie_name": "access_token",
        "csrf_token_cookie_name": "csrf_token",
        "csrf_header_name": "X-CSRF-Token",
        "cookie_secure": True,
        "cookie_samesite": "lax",
        "email_verification_token_expire_minutes": 1440,
        "password_reset_token_expire_minutes": 60,
        "email_from": "noreply@example.com",
        "smtp_host": "smtp.example.com",
        "smtp_port": 587,
        "smtp_username": "user",
        "smtp_password": "password",
        "smtp_use_tls": True,
        "auth_rate_limit_enabled": True,
        "auth_rate_limit_window_seconds": 60,
        "login_rate_limit_max_attempts": 5,
        "signup_rate_limit_max_attempts": 5,
    }
    values.update(overrides)
    return Settings(**values)


def test_production_rejects_default_secret_key():
    settings = make_settings(secret_key=DEFAULT_SECRET_KEY)

    try:
        settings.validate()
    except RuntimeError as exc:
        assert "SECRET_KEY" in str(exc)
    else:
        raise AssertionError("Expected SECRET_KEY validation error.")


def test_production_rejects_default_database_url():
    settings = make_settings(database_url=DEFAULT_DATABASE_URL)

    try:
        settings.validate()
    except RuntimeError as exc:
        assert "DATABASE_URL" in str(exc)
    else:
        raise AssertionError("Expected DATABASE_URL validation error.")


def test_production_requires_secure_cookie():
    settings = make_settings(cookie_secure=False)

    try:
        settings.validate()
    except RuntimeError as exc:
        assert "COOKIE_SECURE" in str(exc)
    else:
        raise AssertionError("Expected COOKIE_SECURE validation error.")


def test_cors_origins_rejects_wildcard():
    settings = make_settings(app_env="development", cors_origins=["*"])

    try:
        settings.validate()
    except RuntimeError as exc:
        assert "CORS_ORIGINS" in str(exc)
    else:
        raise AssertionError("Expected CORS_ORIGINS validation error.")


def test_app_env_rejects_unknown_value():
    settings = make_settings(app_env="prod")

    try:
        settings.validate()
    except RuntimeError as exc:
        assert "APP_ENV" in str(exc)
    else:
        raise AssertionError("Expected APP_ENV validation error.")


def test_production_requires_https_redirect():
    settings = make_settings(force_https=False)

    try:
        settings.validate()
    except RuntimeError as exc:
        assert "FORCE_HTTPS" in str(exc)
    else:
        raise AssertionError("Expected FORCE_HTTPS validation error.")


def test_production_requires_https_app_base_url():
    settings = make_settings(app_base_url="http://example.com")

    try:
        settings.validate()
    except RuntimeError as exc:
        assert "APP_BASE_URL" in str(exc)
    else:
        raise AssertionError("Expected APP_BASE_URL validation error.")


def test_production_requires_explicit_trusted_hosts():
    settings = make_settings(trusted_hosts=["*"])

    try:
        settings.validate()
    except RuntimeError as exc:
        assert "TRUSTED_HOSTS" in str(exc)
    else:
        raise AssertionError("Expected TRUSTED_HOSTS validation error.")


def test_production_requires_smtp_settings():
    settings = make_settings(smtp_host="")

    try:
        settings.validate()
    except RuntimeError as exc:
        assert "SMTP_HOST" in str(exc)
    else:
        raise AssertionError("Expected SMTP_HOST validation error.")
