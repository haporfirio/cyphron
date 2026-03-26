"""Tests for startup configuration validation (HARD-06)."""
import pytest
from unittest.mock import patch


def test_default_secret_key_rejected_in_production():
    """HARD-06: App refuses to start with default SECRET_KEY in production."""
    with patch("app.config.settings") as mock_settings:
        mock_settings.BACKEND_URL = "https://cyphron.example.com"
        mock_settings.SECRET_KEY = "change-me-in-production-use-secrets-token-urlsafe-32"
        mock_settings.ENCRYPTION_KEY = "dGVzdC1lbmNyeXB0aW9uLWtleS0xMjM0NTY3ODk="

        from app.config import _validate_production_config
        with pytest.raises(SystemExit):
            _validate_production_config()


def test_missing_encryption_key_rejected_in_production():
    """HARD-06/D-06: App refuses to start without ENCRYPTION_KEY in production."""
    with patch("app.config.settings") as mock_settings:
        mock_settings.BACKEND_URL = "https://cyphron.example.com"
        mock_settings.SECRET_KEY = "a-real-secure-key-not-the-default-one"
        mock_settings.ENCRYPTION_KEY = ""

        from app.config import _validate_production_config
        with pytest.raises(SystemExit):
            _validate_production_config()


def test_dev_mode_allows_defaults():
    """Dev mode (localhost) allows default SECRET_KEY and empty ENCRYPTION_KEY."""
    with patch("app.config.settings") as mock_settings:
        mock_settings.BACKEND_URL = "http://localhost:8000"
        mock_settings.SECRET_KEY = "change-me-in-production-use-secrets-token-urlsafe-32"
        mock_settings.ENCRYPTION_KEY = ""

        from app.config import _validate_production_config
        # Should NOT raise
        _validate_production_config()
