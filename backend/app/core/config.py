import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[3]
BACKEND_DIR = BASE_DIR / "backend"
DEFAULT_DATABASE_URL = f"sqlite:///{BACKEND_DIR / 'data' / 'app.db'}"
DEFAULT_SECRET_KEY = "change-this-development-secret"
DEFAULT_ACCESS_TOKEN_COOKIE_NAME = "access_token"
CSRF_TOKEN_COOKIE_NAME = "csrf_token"
CSRF_HEADER_NAME = "X-CSRF-Token"
ENV_FILE = BACKEND_DIR / ".env"
DEFAULT_APP_BASE_URL = "http://127.0.0.1:8000"
APP_ENV_CHOICES = {"development", "test", "production"}


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return

    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue

        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _get_int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default

    try:
        return int(value)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer.") from exc


def _get_bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default

    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False

    raise RuntimeError(f"{name} must be a boolean.")


def _get_list_env(name: str, default: list[str]) -> list[str]:
    value = os.getenv(name)
    if value is None:
        return default

    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    database_url: str
    secret_key: str
    access_token_expire_minutes: int
    algorithm: str
    app_base_url: str
    app_env: str
    cors_origins: list[str]
    trusted_hosts: list[str]
    force_https: bool
    security_headers_enabled: bool
    access_token_cookie_name: str
    csrf_token_cookie_name: str
    csrf_header_name: str
    cookie_secure: bool
    cookie_samesite: str
    email_verification_token_expire_minutes: int
    password_reset_token_expire_minutes: int
    email_from: str
    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_password: str
    smtp_use_tls: bool
    auth_rate_limit_enabled: bool
    auth_rate_limit_window_seconds: int
    login_rate_limit_max_attempts: int
    signup_rate_limit_max_attempts: int

    def validate(self) -> None:
        if self.app_env not in APP_ENV_CHOICES:
            allowed_values = ", ".join(sorted(APP_ENV_CHOICES))
            raise RuntimeError(f"APP_ENV must be one of: {allowed_values}.")

        if "*" in self.cors_origins:
            raise RuntimeError("CORS_ORIGINS cannot contain '*'.")

        if self.app_env == "production":
            if self.secret_key == DEFAULT_SECRET_KEY:
                raise RuntimeError("SECRET_KEY must be set in production.")
            if self.database_url == DEFAULT_DATABASE_URL:
                raise RuntimeError("DATABASE_URL must be set in production.")
            if not self.cookie_secure:
                raise RuntimeError("COOKIE_SECURE must be true in production.")
            if not self.force_https:
                raise RuntimeError("FORCE_HTTPS must be true in production.")
            if not self.app_base_url.startswith("https://"):
                raise RuntimeError("APP_BASE_URL must use https in production.")
            if not self.trusted_hosts or "*" in self.trusted_hosts:
                raise RuntimeError("TRUSTED_HOSTS must be explicit in production.")
            if not self.smtp_host:
                raise RuntimeError("SMTP_HOST must be set in production.")
            if not self.email_from:
                raise RuntimeError("EMAIL_FROM must be set in production.")

        if self.cookie_samesite not in {"lax", "strict", "none"}:
            raise RuntimeError("COOKIE_SAMESITE must be one of: lax, strict, none.")

        if self.cookie_samesite == "none" and not self.cookie_secure:
            raise RuntimeError("COOKIE_SECURE must be true when COOKIE_SAMESITE=none.")

        positive_int_settings = {
            "ACCESS_TOKEN_EXPIRE_MINUTES": self.access_token_expire_minutes,
            "EMAIL_VERIFICATION_TOKEN_EXPIRE_MINUTES": (
                self.email_verification_token_expire_minutes
            ),
            "PASSWORD_RESET_TOKEN_EXPIRE_MINUTES": (
                self.password_reset_token_expire_minutes
            ),
            "SMTP_PORT": self.smtp_port,
            "AUTH_RATE_LIMIT_WINDOW_SECONDS": self.auth_rate_limit_window_seconds,
            "LOGIN_RATE_LIMIT_MAX_ATTEMPTS": self.login_rate_limit_max_attempts,
            "SIGNUP_RATE_LIMIT_MAX_ATTEMPTS": self.signup_rate_limit_max_attempts,
        }
        for name, value in positive_int_settings.items():
            if value <= 0:
                raise RuntimeError(f"{name} must be greater than 0.")


def load_settings() -> Settings:
    _load_env_file(ENV_FILE)
    app_env = os.getenv("APP_ENV", "development").lower()

    settings = Settings(
        database_url=os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL),
        secret_key=os.getenv("SECRET_KEY", DEFAULT_SECRET_KEY),
        access_token_expire_minutes=_get_int_env(
            "ACCESS_TOKEN_EXPIRE_MINUTES",
            60 * 24,
        ),
        algorithm=os.getenv("ALGORITHM", "HS256"),
        app_base_url=os.getenv("APP_BASE_URL", DEFAULT_APP_BASE_URL).rstrip("/"),
        app_env=app_env,
        cors_origins=_get_list_env(
            "CORS_ORIGINS",
            ["http://127.0.0.1:8000", "http://localhost:8000"],
        ),
        trusted_hosts=_get_list_env(
            "TRUSTED_HOSTS",
            ["127.0.0.1", "localhost", "testserver"],
        ),
        force_https=_get_bool_env("FORCE_HTTPS", app_env == "production"),
        security_headers_enabled=_get_bool_env("SECURITY_HEADERS_ENABLED", True),
        access_token_cookie_name=os.getenv(
            "ACCESS_TOKEN_COOKIE_NAME",
            DEFAULT_ACCESS_TOKEN_COOKIE_NAME,
        ),
        csrf_token_cookie_name=CSRF_TOKEN_COOKIE_NAME,
        csrf_header_name=CSRF_HEADER_NAME,
        cookie_secure=_get_bool_env("COOKIE_SECURE", app_env == "production"),
        cookie_samesite=os.getenv("COOKIE_SAMESITE", "lax").lower(),
        email_verification_token_expire_minutes=_get_int_env(
            "EMAIL_VERIFICATION_TOKEN_EXPIRE_MINUTES",
            60 * 24,
        ),
        password_reset_token_expire_minutes=_get_int_env(
            "PASSWORD_RESET_TOKEN_EXPIRE_MINUTES",
            60,
        ),
        email_from=os.getenv("EMAIL_FROM", ""),
        smtp_host=os.getenv("SMTP_HOST", ""),
        smtp_port=_get_int_env("SMTP_PORT", 587),
        smtp_username=os.getenv("SMTP_USERNAME", ""),
        smtp_password=os.getenv("SMTP_PASSWORD", ""),
        smtp_use_tls=_get_bool_env("SMTP_USE_TLS", True),
        auth_rate_limit_enabled=_get_bool_env("AUTH_RATE_LIMIT_ENABLED", True),
        auth_rate_limit_window_seconds=_get_int_env(
            "AUTH_RATE_LIMIT_WINDOW_SECONDS",
            60,
        ),
        login_rate_limit_max_attempts=_get_int_env(
            "LOGIN_RATE_LIMIT_MAX_ATTEMPTS",
            5,
        ),
        signup_rate_limit_max_attempts=_get_int_env(
            "SIGNUP_RATE_LIMIT_MAX_ATTEMPTS",
            5,
        ),
    )
    settings.validate()
    return settings


settings = load_settings()

DATABASE_URL = settings.database_url
SECRET_KEY = settings.secret_key
ACCESS_TOKEN_EXPIRE_MINUTES = settings.access_token_expire_minutes
ALGORITHM = settings.algorithm
