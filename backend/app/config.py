from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://cyphron:cyphron_dev@localhost:5432/cyphron"
    REDIS_URL: str = "redis://localhost:6379/0"
    SECRET_KEY: str = "change-me-in-production-use-secrets-token-urlsafe-32"
    SESSION_EXPIRE_DAYS: int = 7
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8000"
    TELEGRAM_BOT_TOKEN: str = ""
    GEOIP_DB_PATH: str = ""

    model_config = {"env_file": ".env"}


settings = Settings()
