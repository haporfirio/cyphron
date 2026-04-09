import sys

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://cyphron:cyphron_dev@localhost:5432/cyphron"
    REDIS_URL: str = "redis://localhost:6379/0"
    SECRET_KEY: str = "change-me-in-production-use-secrets-token-urlsafe-32"
    ENCRYPTION_KEY: str = ""
    SESSION_EXPIRE_DAYS: int = 7
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    OPERATOR_EMAIL: str = ""  # Defaults to SMTP_FROM if empty
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8000"
    TELEGRAM_BOT_TOKEN: str = ""
    NVD_API_KEY: str = ""
    GEOIP_DB_PATH: str = "data/GeoLite2-Country.mmdb"
    OPENROUTER_API_KEY: str = ""
    AI_MODEL: str = "meta-llama/llama-3.3-70b-instruct"
    AI_MAX_TOKENS_ON_DEMAND: int = 500
    AI_MAX_TOKENS_DAILY: int = 1500
    OPENROUTER_HTTP_REFERER: str = "https://cyphron.com"
    OPENROUTER_X_TITLE: str = "Cyphron Security"
    LOG_RETENTION_DAYS: int = 90
    RATE_SPIKE_MULTIPLIER: float = 3.0
    RATE_SPIKE_WINDOW_MINUTES: int = 5
    BRUTE_FORCE_THRESHOLD: int = 10
    BRUTE_FORCE_WINDOW_MINUTES: int = 5
    BASELINE_LEARNING_DAYS: int = 7

    # Alert email AI reformulation (D-06, D-14)
    AI_ALERT_EMAIL_MODEL: str = "meta-llama/llama-3.1-8b-instruct"
    AI_ALERT_EMAIL_MAX_TOKENS: int = 400
    ALERT_EMAIL_WINDOW_SECONDS: int = 900  # 15 minutes per D-06

    # Cloudflare Access (zero-trust)
    CF_AUD_TAG: str = ""
    CF_TEAM_DOMAIN: str = ""

    # Supabase (Phase 9+: client auth)
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""

    # Stripe (Phase 12: billing)
    STRIPE_SECRET_KEY: str = ""
    STRIPE_PUBLISHABLE_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""
    STRIPE_PIX_ENABLED: bool = False  # D-09: enable when Pix Automatico verified

    model_config = {"env_file": ".env"}


settings = Settings()

_DEFAULT_SECRET_KEYS = {
    "change-me-in-production-use-secrets-token-urlsafe-32",
}


def _validate_production_config():
    """Refuse to start in production with insecure configuration."""
    is_prod = not settings.BACKEND_URL.startswith("http://localhost")
    if is_prod:
        if settings.SECRET_KEY in _DEFAULT_SECRET_KEYS:
            print(
                "FATAL: SECRET_KEY is set to a default value. "
                "Set a secure SECRET_KEY for production.",
                file=sys.stderr,
            )
            sys.exit(1)
        if not settings.ENCRYPTION_KEY:
            print(
                "FATAL: ENCRYPTION_KEY is not set. Generate one with: "
                'python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"',
                file=sys.stderr,
            )
            sys.exit(1)
        if not settings.CF_AUD_TAG:
            print(
                "FATAL: CF_AUD_TAG is not set. "
                "Find it in Cloudflare Zero Trust Dashboard -> Access -> Applications -> AUD tag.",
                file=sys.stderr,
            )
            sys.exit(1)
        if not settings.CF_TEAM_DOMAIN:
            print(
                "FATAL: CF_TEAM_DOMAIN is not set. "
                "Find it in Cloudflare Zero Trust Dashboard -> Settings -> Team domain "
                "(e.g. https://yourteam.cloudflareaccess.com).",
                file=sys.stderr,
            )
            sys.exit(1)
        if not settings.STRIPE_SECRET_KEY:
            print(
                "FATAL: STRIPE_SECRET_KEY is not set. "
                "Get it from Stripe Dashboard -> Developers -> API keys.",
                file=sys.stderr,
            )
            sys.exit(1)
        if not settings.STRIPE_WEBHOOK_SECRET:
            print(
                "FATAL: STRIPE_WEBHOOK_SECRET is not set. "
                "Get it from Stripe Dashboard -> Developers -> Webhooks -> signing secret.",
                file=sys.stderr,
            )
            sys.exit(1)


_validate_production_config()
