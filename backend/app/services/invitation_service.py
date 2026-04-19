"""Invitation service for invite-only client onboarding (Phase 11).

Handles token generation, account activation, and token validation.
Token stored as SHA-256 hash -- plaintext never persisted.
"""
import hashlib
import logging
import secrets
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.client import Client
from app.models.client_user import ClientUser, ClientUserRole
from app.models.invitation import Invitation
from app.services.supabase_service import _get_supabase_admin

logger = logging.getLogger(__name__)


async def create_invitation(
    email: str, client_id: int, db: AsyncSession
) -> tuple[Invitation, str, bool]:
    """Create an invitation for a client email.

    Returns (invitation, raw_token, email_sent).
    Token is 256-bit via secrets.token_urlsafe(32).

    Idempotent on every side effect (Phase 19-03):
    - If a pending invitation already exists, raise ValueError (caller
      treats this as success so Stripe retries do not double-provision).
    - If the Supabase Auth user already exists for this email, reuse the
      existing UID instead of creating a new one.
    - If the ClientUser bridge row already exists (same supabase_uid or
      same client_id+email), reuse it instead of inserting a duplicate.
    This unblocks Stripe webhook retries after any transient mid-flow
    failure without manual DB cleanup.
    """
    # Check for existing pending invite for same email + client
    existing = await db.execute(
        select(Invitation).where(
            Invitation.email == email,
            Invitation.client_id == client_id,
            Invitation.used_at.is_(None),
            Invitation.expires_at > datetime.utcnow(),
        )
    )
    if existing.scalar_one_or_none():
        raise ValueError("Ja existe um convite pendente para este email")

    # Generate secure token
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()

    # Create invitation record
    invitation = Invitation(
        token_hash=token_hash,
        email=email,
        client_id=client_id,
        expires_at=datetime.utcnow() + timedelta(hours=48),
    )
    db.add(invitation)
    await db.flush()

    # Get or create Supabase Auth user (idempotent — Phase 19-03)
    supabase_uid: str | None = None
    try:
        from supabase_auth.types import AdminUserAttributes

        supabase = _get_supabase_admin()
        try:
            auth_response = supabase.admin.create_user(
                AdminUserAttributes(
                    email=email,
                    email_confirm=True,
                    app_metadata={"client_id": client_id},
                )
            )
            supabase_uid = str(auth_response.user.id)
        except Exception as create_err:
            err_text = str(create_err).lower()
            if "already" in err_text and ("registered" in err_text or "exist" in err_text):
                # Existing Supabase user: look up and reuse UID.
                page = supabase.admin.list_users()
                users_iter = getattr(page, "users", None) or page
                if not isinstance(users_iter, (list, tuple)):
                    users_iter = list(users_iter) if users_iter is not None else []
                needle = email.lower()
                for u in users_iter:
                    candidate_email = (getattr(u, "email", None) or "").lower()
                    if candidate_email == needle:
                        supabase_uid = str(getattr(u, "id"))
                        logger.info(
                            "Supabase user already existed for %s, reusing UID %s",
                            email, supabase_uid,
                        )
                        break
                if not supabase_uid:
                    raise
            else:
                raise
    except Exception as e:
        await db.rollback()
        logger.error(
            "Supabase Auth lookup/create failed for %s: %s", email, e, exc_info=True,
        )
        raise ValueError(f"Falha ao criar conta: {e}")

    # Get or create ClientUser bridge row (idempotent — Phase 19-03)
    cu_lookup = await db.execute(
        select(ClientUser).where(ClientUser.supabase_uid == supabase_uid)
    )
    existing_cu = cu_lookup.scalar_one_or_none()
    if existing_cu is None:
        # No row by UID — second check by (client_id, email) for cases where
        # UID was rotated or the prior attempt partially wrote a row.
        cu_by_email = await db.execute(
            select(ClientUser).where(
                ClientUser.client_id == client_id,
                ClientUser.email == email,
            )
        )
        existing_cu = cu_by_email.scalar_one_or_none()

    if existing_cu is None:
        client_user = ClientUser(
            supabase_uid=supabase_uid,
            client_id=client_id,
            email=email,
            name="Pendente",
            role=ClientUserRole.OWNER.value,
            is_active=False,
        )
        db.add(client_user)
    else:
        # Reuse existing row — keep supabase_uid in sync in case we looked
        # up a new one on Supabase side.
        if existing_cu.supabase_uid != supabase_uid:
            existing_cu.supabase_uid = supabase_uid
        logger.info(
            "ClientUser already existed for client_id=%d email=%s, reusing row id=%d",
            client_id, email, existing_cu.id,
        )

    try:
        await db.commit()
    except Exception as commit_err:
        await db.rollback()
        logger.error(
            "ClientUser commit failed for client_id=%d email=%s uid=%s: %s",
            client_id, email, supabase_uid, commit_err, exc_info=True,
        )
        raise ValueError(f"Falha ao salvar usuario: {commit_err}")

    # Send invitation email (non-blocking -- catch failures)
    email_sent = False
    try:
        from app.utils.email import send_invitation_email
        from app.config import settings

        activation_url = f"{settings.FRONTEND_URL}/activate/{token}"
        client_obj = await db.get(Client, client_id)
        client_name = client_obj.name if client_obj else "sua empresa"
        email_sent = await send_invitation_email(email, client_name, activation_url)
    except Exception as e:
        logger.warning("Failed to send invitation email to %s: %s", email, e)

    logger.info("Invitation created for %s, token=%s...", email, token[:8])
    logger.info("Activation URL: %s/activate/%s", settings.FRONTEND_URL, token)
    return invitation, token, email_sent


async def activate_account(
    token: str, password: str, name: str, db: AsyncSession
) -> str:
    """Activate account with invitation token. Sets Supabase password and activates ClientUser.

    Returns the email address on success.
    Raises ValueError on invalid/expired/used token.
    """
    token_hash = hashlib.sha256(token.encode()).hexdigest()

    # Lookup invitation
    result = await db.execute(
        select(Invitation).where(Invitation.token_hash == token_hash)
    )
    invitation = result.scalar_one_or_none()

    if not invitation:
        raise ValueError("Link de ativacao invalido")
    if invitation.used_at is not None:
        raise ValueError("Conta ja ativada")
    if invitation.expires_at < datetime.utcnow():
        raise ValueError("Convite expirado")

    # Find the ClientUser created during invitation
    cu_result = await db.execute(
        select(ClientUser).where(
            ClientUser.email == invitation.email,
            ClientUser.client_id == invitation.client_id,
        )
    )
    client_user = cu_result.scalar_one_or_none()
    if not client_user:
        raise ValueError("Usuario nao encontrado")

    # Set Supabase password (T-11-08: password BEFORE is_active=True)
    try:
        from supabase_auth.types import AdminUserAttributes

        supabase = _get_supabase_admin()
        supabase.admin.update_user_by_id(
            client_user.supabase_uid,
            AdminUserAttributes(password=password),
        )
    except Exception as e:
        logger.error("Supabase password update failed for %s: %s", invitation.email, e)
        raise ValueError(f"Falha ao definir senha: {e}")

    # Activate user and mark token used
    client_user.is_active = True
    client_user.name = name
    invitation.used_at = datetime.utcnow()
    await db.commit()

    logger.info("Account activated for %s (client_id=%d)", invitation.email, invitation.client_id)
    return invitation.email


async def validate_token(
    token: str, db: AsyncSession
) -> tuple[bool, str, str, str]:
    """Validate invitation token without consuming it.

    Returns (valid, email, company_name, error_state).
    error_state: "" | "expired" | "used" | "invalid"
    """
    token_hash = hashlib.sha256(token.encode()).hexdigest()

    result = await db.execute(
        select(Invitation)
        .where(Invitation.token_hash == token_hash)
        .options(selectinload(Invitation.client))
    )
    invitation = result.scalar_one_or_none()

    if not invitation:
        return False, "", "", "invalid"
    if invitation.used_at is not None:
        return False, invitation.email, "", "used"
    if invitation.expires_at < datetime.utcnow():
        return False, invitation.email, "", "expired"

    company_name = invitation.client.name if invitation.client else ""
    return True, invitation.email, company_name, ""
