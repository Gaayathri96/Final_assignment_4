"""Application settings, loaded from environment variables / backend/.env."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "SlotEase API"
    ENVIRONMENT: str = "development"

    DATABASE_URL: str = "postgresql://slotease:slotease@localhost:5432/slotease"

    SECRET_KEY: str = "change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 12

    # Comma separated list of allowed frontend origins
    ALLOWED_ORIGINS: str = "http://localhost:5173"
    FRONTEND_URL: str = "http://localhost:5173"

    DEFAULT_TIMEZONE: str = "Asia/Kolkata"
    SLOT_INTERVAL_MIN: int = 15
    BOOKING_WINDOW_DAYS: int = 30

    # Notifications (all optional: without them, confirmations are only logged)
    RESEND_API_KEY: str = ""
    EMAIL_FROM: str = "SlotEase <onboarding@resend.dev>"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""

    @property
    def origins(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    @property
    def sqlalchemy_url(self) -> str:
        # Render / Heroku style URLs start with postgres:// which SQLAlchemy rejects.
        url = self.DATABASE_URL
        if url.startswith("postgres://"):
            url = "postgresql://" + url[len("postgres://"):]
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

if settings.ENVIRONMENT == "production" and settings.SECRET_KEY in ("", "change-me"):
    raise RuntimeError("Set a strong SECRET_KEY in the environment before running in production")
