"""Tests for invitation service (Phase 11).

RED phase: tests call invitation_service functions that don't exist yet.
They should FAIL until Task 2 implements the service.
"""
import datetime
import hashlib
from unittest.mock import patch, MagicMock, AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.invitation import Invitation
from app.models.client import Client
from app.models.client_user import ClientUser


@pytest.mark.asyncio
async def test_create_invitation_generates_secure_token(test_session: AsyncSession):
    """create_invitation should generate a 256-bit token and store its SHA-256 hash."""
    from app.services.invitation_service import create_invitation

    # Create a test client first
    client = Client(name="Empresa Teste", email="contato@teste.com", setup_status="active")
    test_session.add(client)
    await test_session.flush()

    with patch("app.services.invitation_service._get_supabase_admin") as mock_supa:
        mock_admin = MagicMock()
        mock_user_resp = MagicMock()
        mock_user_resp.user.id = "fake-supabase-uid-001"
        mock_admin.admin.create_user.return_value = mock_user_resp
        mock_supa.return_value = mock_admin

        with patch("app.services.invitation_service.send_invitation_email", new_callable=AsyncMock, return_value=True):
            invitation, token, email_sent = await create_invitation(
                email="cliente@teste.com",
                client_id=client.id,
                db=test_session,
            )

    # Token should be url-safe base64 (43 chars for 32 bytes)
    assert len(token) >= 32
    # DB stores SHA-256 hash, not plaintext
    expected_hash = hashlib.sha256(token.encode()).hexdigest()
    assert invitation.token_hash == expected_hash
    assert invitation.email == "cliente@teste.com"
    assert invitation.used_at is None


@pytest.mark.asyncio
async def test_activate_account_valid_token(test_session: AsyncSession):
    """activate_account with valid token should set password and activate user."""
    from app.services.invitation_service import create_invitation, activate_account

    client = Client(name="Empresa Ativa", email="ativa@teste.com", setup_status="active")
    test_session.add(client)
    await test_session.flush()

    with patch("app.services.invitation_service._get_supabase_admin") as mock_supa:
        mock_admin = MagicMock()
        mock_user_resp = MagicMock()
        mock_user_resp.user.id = "fake-supabase-uid-002"
        mock_admin.admin.create_user.return_value = mock_user_resp
        mock_supa.return_value = mock_admin

        with patch("app.services.invitation_service.send_invitation_email", new_callable=AsyncMock, return_value=True):
            invitation, token, _ = await create_invitation(
                email="ativar@teste.com",
                client_id=client.id,
                db=test_session,
            )

        # Now activate
        email = await activate_account(
            token=token,
            password="SecurePass123!",
            name="Cliente Ativo",
            db=test_session,
        )

    assert email == "ativar@teste.com"
    # Verify invitation is marked as used
    await test_session.refresh(invitation)
    assert invitation.used_at is not None


@pytest.mark.asyncio
async def test_activate_account_expired_token(test_session: AsyncSession):
    """activate_account with expired token (>48h) should raise ValueError."""
    from app.services.invitation_service import activate_account

    client = Client(name="Empresa Exp", email="exp@teste.com", setup_status="active")
    test_session.add(client)
    await test_session.flush()

    # Create expired invitation directly in DB
    import secrets
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    expired_invite = Invitation(
        token_hash=token_hash,
        email="expirado@teste.com",
        client_id=client.id,
        expires_at=datetime.datetime.utcnow() - datetime.timedelta(hours=1),
    )
    test_session.add(expired_invite)

    # Also create a ClientUser for this invitation
    client_user = ClientUser(
        supabase_uid="fake-uid-expired",
        client_id=client.id,
        email="expirado@teste.com",
        name="Pendente",
        role="owner",
        is_active=False,
    )
    test_session.add(client_user)
    await test_session.flush()

    with pytest.raises(ValueError, match="Convite expirado"):
        await activate_account(
            token=token,
            password="SecurePass123!",
            name="Cliente Expirado",
            db=test_session,
        )


@pytest.mark.asyncio
async def test_activate_account_used_token(test_session: AsyncSession):
    """activate_account with already-used token should raise ValueError."""
    from app.services.invitation_service import activate_account

    client = Client(name="Empresa Usada", email="usada@teste.com", setup_status="active")
    test_session.add(client)
    await test_session.flush()

    # Create already-used invitation
    import secrets
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    used_invite = Invitation(
        token_hash=token_hash,
        email="usado@teste.com",
        client_id=client.id,
        expires_at=datetime.datetime.utcnow() + datetime.timedelta(hours=24),
        used_at=datetime.datetime.utcnow() - datetime.timedelta(hours=1),
    )
    test_session.add(used_invite)
    await test_session.flush()

    with pytest.raises(ValueError, match="Conta ja ativada"):
        await activate_account(
            token=token,
            password="SecurePass123!",
            name="Cliente Usado",
            db=test_session,
        )
