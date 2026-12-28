"""Application settings, loaded from environment variables / .env (never hard-code secrets)."""
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "Resume Screener & Job-Match Recommender"
    ENVIRONMENT: str = "development"  # development | test | production
    DATABASE_URL: str = "postgresql+psycopg://resume:resume@localhost:5432/resume_screener"

    JWT_SECRET_KEY: str = "change-me-in-.env"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    FRONTEND_URL: str = "http://localhost:5173"

    UPLOAD_DIR: Path = BACKEND_DIR / "storage" / "uploads"
    MAX_UPLOAD_MB: int = 5

    # Email: "console" (development: nothing is sent; links are logged and, if
    # DEV_EXPOSE_TOKENS=true, returned in the API response) or "smtp".
    EMAIL_MODE: str = "console"
    DEV_EXPOSE_TOKENS: bool = True
    REQUIRE_EMAIL_VERIFICATION: bool = True
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    SMTP_USE_TLS: bool = True

    RATE_LIMIT_ENABLED: bool = True
    AUTH_RATE_LIMIT: int = 10           # requests ...
    AUTH_RATE_WINDOW_SECONDS: int = 60  # ... per window per IP for sensitive endpoints

    @field_validator("DATABASE_URL")
    @classmethod
    def _db_driver(cls, v: str) -> str:
        # Hosting providers often hand out postgres:// URLs; use the psycopg 3 driver explicitly.
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v

    @field_validator("EMAIL_MODE")
    @classmethod
    def _mode(cls, v: str) -> str:
        v = v.lower()
        if v not in {"console", "smtp"}:
            raise ValueError("EMAIL_MODE must be 'console' or 'smtp'")
        return v

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @property
    def dev_tokens_exposed(self) -> bool:
        return self.EMAIL_MODE == "console" and self.DEV_EXPOSE_TOKENS and not self.is_production


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    if s.is_production and s.JWT_SECRET_KEY == "change-me-in-.env":
        raise RuntimeError("JWT_SECRET_KEY must be set in production")
    return s
