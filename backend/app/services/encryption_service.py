"""Fernet encryption service for at-rest credential protection (HARD-07).

Uses ENCRYPTION_KEY env var (separate from SECRET_KEY per D-05).
"""
import hashlib

from cryptography.fernet import Fernet
from app.config import settings

_fernet = None


def _get_fernet() -> Fernet:
    """Lazy-init Fernet instance. In dev, uses a deterministic fallback key."""
    global _fernet
    if _fernet is None:
        key = settings.ENCRYPTION_KEY
        if not key:
            # Dev fallback -- _validate_production_config blocks this in prod
            key = Fernet.generate_key().decode()
        _fernet = Fernet(key.encode() if isinstance(key, str) else key)
    return _fernet


def encrypt_value(plaintext: str) -> str:
    """Encrypt a plaintext string with Fernet. Returns base64-encoded ciphertext."""
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_value(ciphertext: str) -> str:
    """Decrypt a Fernet token. Returns plaintext string."""
    return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")


def hash_value(plaintext: str) -> str:
    """SHA-256 hash of a plaintext string. Used for indexed lookups on encrypted fields."""
    return hashlib.sha256(plaintext.encode("utf-8")).hexdigest()
