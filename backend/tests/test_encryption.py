"""Tests for credential encryption at rest (HARD-07) and session invalidation (HARD-08)."""
import datetime

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession
from sqlalchemy import text

from app.services.encryption_service import encrypt_value, decrypt_value, hash_value


# --- Unit tests for encryption service ---


def test_encrypt_decrypt_roundtrip():
    """HARD-07: Encrypted value can be decrypted back to original."""
    original = "my-secret-api-key-12345"
    encrypted = encrypt_value(original)
    decrypted = decrypt_value(encrypted)
    assert decrypted == original
    assert encrypted != original  # Must not be plaintext


def test_encrypt_produces_different_ciphertext():
    """Fernet uses random IV, so same plaintext produces different ciphertext."""
    value = "same-value"
    enc1 = encrypt_value(value)
    enc2 = encrypt_value(value)
    assert enc1 != enc2  # Different ciphertext due to random IV
    assert decrypt_value(enc1) == value
    assert decrypt_value(enc2) == value


def test_hash_value_deterministic():
    """SHA-256 hash is deterministic -- same input always gives same output."""
    value = "my-api-key"
    hash1 = hash_value(value)
    hash2 = hash_value(value)
    assert hash1 == hash2
    assert len(hash1) == 64  # SHA-256 hex digest is 64 chars


def test_hash_value_different_for_different_inputs():
    """Different inputs produce different hashes."""
    assert hash_value("key-a") != hash_value("key-b")


# --- Integration tests for encrypted client credentials ---


async def test_api_key_stored_encrypted(async_client, auth_helper, test_engine):
    """HARD-07: API key is stored as hash + encrypted, not plaintext."""
    # Login
    login_resp = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_resp.cookies

    # Create a client
    create_resp = await async_client.post(
        "/api/clients/",
        json={"name": "EncryptTest", "email": "enc@test.com"},
        cookies=cookies,
    )
    assert create_resp.status_code == 201
    client_id = create_resp.json()["id"]

    # Generate API key
    key_resp = await async_client.post(
        f"/api/clients/{client_id}/api-key",
        cookies=cookies,
    )
    assert key_resp.status_code == 200
    plaintext_key = key_resp.json()["api_key"]

    # Query DB directly to verify encryption
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        result = await session.execute(
            text("SELECT api_key_hash, api_key_encrypted FROM clients WHERE id = :id"),
            {"id": client_id},
        )
        row = result.fetchone()
        assert row is not None
        db_hash, db_encrypted = row

        # Hash should match
        assert db_hash == hash_value(plaintext_key)
        # Encrypted value should NOT be the plaintext
        assert db_encrypted != plaintext_key
        assert db_encrypted is not None
        # Decrypting should give back the plaintext
        assert decrypt_value(db_encrypted) == plaintext_key


async def test_api_key_regeneration_updates_hash(async_client, auth_helper, test_engine):
    """HARD-07: Regenerating API key updates both hash and encrypted value."""
    login_resp = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_resp.cookies

    create_resp = await async_client.post(
        "/api/clients/",
        json={"name": "RegenTest", "email": "regen@test.com"},
        cookies=cookies,
    )
    client_id = create_resp.json()["id"]

    # Generate first key
    key1_resp = await async_client.post(f"/api/clients/{client_id}/api-key", cookies=cookies)
    key1 = key1_resp.json()["api_key"]

    # Regenerate
    key2_resp = await async_client.post(f"/api/clients/{client_id}/api-key/regenerate", cookies=cookies)
    key2 = key2_resp.json()["api_key"]

    assert key1 != key2

    # Verify hash updated
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        result = await session.execute(
            text("SELECT api_key_hash FROM clients WHERE id = :id"),
            {"id": client_id},
        )
        db_hash = result.scalar_one()
        assert db_hash == hash_value(key2)
        assert db_hash != hash_value(key1)


async def test_password_reset_invalidates_sessions(async_client, auth_helper, test_engine):
    """HARD-08: Password reset invalidates all existing sessions."""
    # Login to create a session
    login_resp = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    assert login_resp.status_code == 200
    cookies = login_resp.cookies

    # Verify session works
    me_resp = await async_client.get("/api/auth/me", cookies=cookies)
    assert me_resp.status_code == 200

    # Get the reset token from the JWT (create one manually for testing)
    import hashlib
    import jwt as pyjwt
    from app.config import settings
    from app.utils.security import hash_password as _hp

    # Compute pwd_chk from the actual DB password hash (mirrors auth_service.forgot_password)
    from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession
    from sqlalchemy import text
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as db_sess:
        result = await db_sess.execute(
            text("SELECT password_hash FROM users WHERE id = :id"),
            {"id": auth_helper["user_id"]},
        )
        db_pwd_hash = result.scalar_one()
    pwd_chk = hashlib.sha256(db_pwd_hash.encode()).hexdigest()[:16]

    reset_payload = {
        "sub": str(auth_helper["user_id"]),
        "pwd_chk": pwd_chk,
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=15),
    }
    reset_token = pyjwt.encode(reset_payload, settings.SECRET_KEY, algorithm="HS256")

    # Reset password
    reset_resp = await async_client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "new_password": "NewSecurePass123!"},
    )
    assert reset_resp.status_code == 200

    # Original session should now be invalidated
    me_resp2 = await async_client.get("/api/auth/me", cookies=cookies)
    assert me_resp2.status_code == 401
