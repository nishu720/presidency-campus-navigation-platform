from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEV_JWT_FALLBACK = "presidency-campus-connect-3d-dev-secret-key-change-in-prod-2026"
_INSECURE_JWT_VALUES = {
    "",
    _DEV_JWT_FALLBACK,
    "change-this-to-a-long-random-256-bit-secret-key",
    "replace-with-strong-random-secret-key-at-least-32-chars",
    "secret",
    "changeme",
}
_DEV_CORS_DEFAULT = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000"


class Settings(BaseSettings):
    APP_NAME: str = "Presidency University - Campus Connect 3D"
    APP_ENV: str = "development"
    DATABASE_URL: str = "sqlite:///./campus_connect.db"
    JWT_SECRET_KEY: str = _DEV_JWT_FALLBACK
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 720
    CORS_ORIGINS: str = _DEV_CORS_DEFAULT
    TRUST_PROXY_HEADERS: bool = True
    RENDER_EXTERNAL_URL: str = ""

    # Optional production bootstrap admin (no hardcoded default password!)
    INITIAL_ADMIN_USERNAME: str = ""
    INITIAL_ADMIN_EMAIL: str = ""
    INITIAL_ADMIN_PASSWORD: str = ""
    INITIAL_ADMIN_FULL_NAME: str = "Campus Operations Admin"

    # Provider-independent SMTP settings for secure password reset emails
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    SMTP_FROM_NAME: str = "Presidency University Campus Connect 3D"
    SMTP_USE_TLS: bool = True
    SMTP_USE_SSL: bool = False
    SMTP_TIMEOUT_SEC: int = 10
    PASSWORD_RESET_TOKEN_EXPIRE_MINUTES: int = 15
    PASSWORD_RESET_URL_BASE: str = ""

    # Optional backend-only LLM keys
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.strip().lower() in ("production", "prod")

    @property
    def cors_origin_list(self) -> List[str]:
        raw = (self.CORS_ORIGINS or "").strip()
        if self.is_production and raw == _DEV_CORS_DEFAULT:
            origins: List[str] = []
        else:
            origins = [o.strip().rstrip("/") for o in raw.split(",") if o.strip() and o.strip() != "*"]

        render_url = (self.RENDER_EXTERNAL_URL or "").strip().rstrip("/")
        if render_url and render_url not in origins:
            origins.append(render_url)
        return origins

    def validate_production_security(self) -> None:
        """Fail fast at startup if insecure defaults remain when APP_ENV=production."""
        if not self.is_production:
            return

        secret = (self.JWT_SECRET_KEY or "").strip()
        if secret in _INSECURE_JWT_VALUES or len(secret) < 32:
            raise RuntimeError(
                "SECURITY CONFIGURATION ERROR: JWT_SECRET_KEY must be a strong random secret "
                "of at least 32 characters in production (never use the development fallback)."
            )

        if self.JWT_ALGORITHM not in ("HS256", "HS384", "HS512"):
            raise RuntimeError(
                "SECURITY CONFIGURATION ERROR: JWT_ALGORITHM must be HS256, HS384, or HS512."
            )

        if any(o.strip() == "*" for o in (self.CORS_ORIGINS or "").split(",")):
            raise RuntimeError(
                "SECURITY CONFIGURATION ERROR: Wildcard '*' is forbidden in CORS_ORIGINS in production."
            )

        if not (5 <= int(self.JWT_EXPIRE_MINUTES) <= 10080):
            raise RuntimeError(
                "SECURITY CONFIGURATION ERROR: JWT_EXPIRE_MINUTES must be between 5 and 10080."
            )

        if not (5 <= int(self.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES) <= 120):
            raise RuntimeError(
                "SECURITY CONFIGURATION ERROR: PASSWORD_RESET_TOKEN_EXPIRE_MINUTES must be between 5 and 120."
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()
