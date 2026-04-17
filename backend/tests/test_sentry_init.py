"""Phase 18 Wave 0: Sentry backend init smoke tests.

Covers: OBS-01, T-18-04 (init scrubbing hook LGPD).
Most tests are RED until Plan 18-03 lands app/core/sentry.py — they use
``pytest.importorskip`` so test collection never breaks.

GREEN expectation after Plan 18-03:
- ``init_sentry()`` sem DSN = no-op silencioso
- ``init_sentry()`` com DSN fake = chama ``sentry_sdk.init`` sem raise
- ``before_send(event)`` raspa ``request.data.password`` → "[Filtered]"
- ``before_send(event)`` raspa ``request.headers.authorization`` → "[Filtered]"
"""
import pytest


def test_init_sentry_does_not_crash_without_dsn(monkeypatch):
    """OBS-01: init_sentry() é no-op quando SENTRY_DSN não existe."""
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    sentry_module = pytest.importorskip("app.core.sentry")
    # Must not raise
    sentry_module.init_sentry()


def test_init_sentry_with_fake_dsn(monkeypatch):
    """OBS-01: init_sentry() aceita DSN bem-formado sem raise."""
    monkeypatch.setenv("SENTRY_DSN", "https://public@sentry.example.com/1")
    monkeypatch.setenv("SENTRY_ENVIRONMENT", "test")
    sentry_module = pytest.importorskip("app.core.sentry")
    sentry_module.init_sentry()


def test_before_send_scrubs_password():
    """OBS-01 + D-20 LGPD: before_send raspa qualquer chave 'password'."""
    sentry_module = pytest.importorskip("app.core.sentry")
    if not hasattr(sentry_module, "before_send"):
        pytest.skip("before_send hook ainda não implementado (Plan 18-03)")
    event = {
        "request": {
            "data": {"email": "a@b.com", "password": "secret123"},
        }
    }
    scrubbed = sentry_module.before_send(event, None)
    assert scrubbed is not None
    assert scrubbed["request"]["data"]["password"] == "[Filtered]"


def test_before_send_scrubs_authorization_header():
    """OBS-01 + D-20: before_send filtra Authorization/Cookie headers."""
    sentry_module = pytest.importorskip("app.core.sentry")
    if not hasattr(sentry_module, "before_send"):
        pytest.skip("before_send hook ainda não implementado (Plan 18-03)")
    event = {
        "request": {
            "headers": {
                "authorization": "Bearer abc",
                "content-type": "application/json",
            },
        }
    }
    scrubbed = sentry_module.before_send(event, None)
    assert scrubbed["request"]["headers"]["authorization"] == "[Filtered]"
    # Non-sensitive header preservado
    assert scrubbed["request"]["headers"]["content-type"] == "application/json"
