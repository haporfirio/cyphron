"""Sentry SDK bootstrap with LGPD-compliant PII scrubbing (OBS-01, D-20).

This module exposes two functions:

- ``init_sentry()``: idempotent boot called from ``app/main.py`` on every
  process start. When ``SENTRY_DSN`` is not set (local dev / CI) it is a
  silent no-op so test suites and local runs never emit to the SaaS.
- ``before_send(event, hint)``: pipeline hook that scrubs request bodies,
  headers, cookies, user email and free-form extras from regex-based PII
  patterns (CPF, CNPJ, card, email) and a denylist of sensitive keys
  (password, token, secret, Authorization header, cf-access JWT).

Design notes
------------
We do not rely on ``send_default_pii=False`` alone because FastAPI
serializes Pydantic ``ValidationError`` payloads into ``event["request"]
["data"]`` which bypasses the SDK's default PII filter. The explicit
``_scrub`` recursion + regex pipeline guarantees no plaintext password or
CPF/CNPJ reaches Sentry's servers.

The Celery/FastAPI/Starlette integrations are attached automatically when
their packages are importable; we pass them explicitly so the SDK emits a
clear error if the integration is missing rather than silently skipping.

References
----------
- Sentry Python SDK docs: https://docs.sentry.io/platforms/python/
- LGPD Art. 46/48 (medidas técnicas) — D-20 in 18-CONTEXT.md
- ASVS V7.3.1 (logging sanitization)
"""
import logging
import re

import sentry_sdk
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.starlette import StarletteIntegration

from app.config import settings

logger = logging.getLogger(__name__)

# PII regex patterns applied to every string encountered during scrubbing.
# Matches Brazilian CPF/CNPJ with punctuation, generic credit-card digit
# runs (13-19 digits with optional separators) and RFC-5322-ish emails.
_PII_PATTERNS = [
    re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),        # CPF
    re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"),  # CNPJ
    re.compile(r"\b(?:\d[ -]*?){13,19}\b"),              # Card numbers
    re.compile(r"[\w\.-]+@[\w\.-]+\.\w+"),               # Email
]

# Headers redacted wholesale — never safe to ship verbatim to a third-party
# observability vendor.
_SENSITIVE_HEADERS = {
    "authorization",
    "cookie",
    "set-cookie",
    "cf-access-jwt-assertion",
    "x-api-key",
}

# Keys redacted wholesale regardless of nesting depth or surrounding context.
_SENSITIVE_KEYS = {
    "password",
    "senha",
    "token",
    "secret",
    "api_key",
    "cpf",
    "cnpj",
}


def _scrub(obj):
    """Recursively scrub a JSON-like object in place-safe manner.

    Dict keys matching ``_SENSITIVE_KEYS`` are replaced with ``[Filtered]``.
    Nested dicts and lists recurse. Strings pass through every regex in
    ``_PII_PATTERNS``; scalars are returned unchanged.
    """
    if isinstance(obj, dict):
        return {
            k: ("[Filtered]" if k.lower() in _SENSITIVE_KEYS else _scrub(v))
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [_scrub(x) for x in obj]
    if isinstance(obj, str):
        scrubbed = obj
        for pat in _PII_PATTERNS:
            scrubbed = pat.sub("[REDACTED]", scrubbed)
        return scrubbed
    return obj


def before_send(event, hint):
    """Pipeline hook invoked by the SDK on every outbound event.

    Returning ``None`` drops the event entirely (used to suppress dev
    noise). Returning the dict ships the sanitized version to Sentry.
    """
    # Drop local-dev noise: we never want laptops firing into the SaaS.
    if event.get("environment") == "local":
        return None

    # Scrub request body + headers + cookies.
    if "request" in event:
        req = event["request"]
        if isinstance(req.get("headers"), dict):
            req["headers"] = {
                k: ("[Filtered]" if k.lower() in _SENSITIVE_HEADERS else v)
                for k, v in req["headers"].items()
            }
        if "data" in req:
            req["data"] = _scrub(req["data"])
        if "cookies" in req:
            req["cookies"] = "[Filtered]"

    # Scrub free-form extras frames may have attached via `set_extra`.
    if "extra" in event:
        event["extra"] = _scrub(event["extra"])

    # Never ship a user email in clear to Sentry (LGPD D-20).
    if isinstance(event.get("user"), dict) and "email" in event["user"]:
        event["user"]["email"] = "[REDACTED]"

    return event


def init_sentry() -> None:
    """Initialize the Sentry SDK if a DSN is configured.

    Invoked as the FIRST line of ``app/main.py`` (before any middleware or
    project import that might raise at import-time). No-op when
    ``SENTRY_DSN`` is empty so local dev + CI never emit events.
    """
    dsn = settings.SENTRY_DSN
    if not dsn:
        logger.info("Sentry disabled (SENTRY_DSN not configured)")
        return

    sentry_sdk.init(
        dsn=dsn,
        environment=settings.SENTRY_ENVIRONMENT or "production",
        release=settings.SENTRY_RELEASE or None,
        send_default_pii=False,          # LGPD D-20 — defense in depth
        traces_sample_rate=0.1,          # 10% perf (free tier friendly)
        profiles_sample_rate=0.0,        # off (paid tier only)
        before_send=before_send,
        integrations=[
            StarletteIntegration(transaction_style="endpoint"),
            FastApiIntegration(transaction_style="endpoint"),
            CeleryIntegration(),
        ],
        ignore_errors=[
            "KeyboardInterrupt",
        ],
    )
    logger.info(
        "Sentry initialized (env=%s, release=%s)",
        settings.SENTRY_ENVIRONMENT,
        settings.SENTRY_RELEASE or "auto",
    )
