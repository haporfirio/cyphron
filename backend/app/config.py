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
    NVD_API_KEY: str = ""
    GEOIP_DB_PATH: str = "data/GeoLite2-Country.mmdb"
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL_ON_DEMAND: str = "claude-3-5-haiku-latest"
    ANTHROPIC_MODEL_DAILY: str = "claude-3-5-sonnet-latest"
    ANTHROPIC_MAX_TOKENS_ON_DEMAND: int = 500
    ANTHROPIC_MAX_TOKENS_DAILY: int = 1500
    LOG_RETENTION_DAYS: int = 90
    RATE_SPIKE_MULTIPLIER: float = 3.0
    RATE_SPIKE_WINDOW_MINUTES: int = 5
    BRUTE_FORCE_THRESHOLD: int = 10
    BRUTE_FORCE_WINDOW_MINUTES: int = 5
    BASELINE_LEARNING_DAYS: int = 7

    model_config = {"env_file": ".env"}


settings = Settings()
