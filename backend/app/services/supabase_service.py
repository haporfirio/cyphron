"""Supabase admin service for server-side operations (Phase 9).

Per D-02: Signup creates DB records first, Supabase Auth second.
Per Pitfall 5: If Supabase call fails, DB rollback cleans up.

Uses supabase_auth (gotrue) directly instead of full supabase SDK
due to pyiceberg build incompatibility with Python 3.14.
"""
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.client import Client
from app.models.client_user import ClientUser, ClientUserRole

logger = logging.getLogger(__name__)

# Lazy init to avoid import-time Supabase client creation when env vars are empty (dev/test)
_supabase_auth_client = None


def _get_supabase_admin():
    """Lazy-initialize Supabase Auth admin client."""
    global _supabase_auth_client
    if _supabase_auth_client is None:
        from supabase_auth import SyncGoTrueClient

        _supabase_auth_client = SyncGoTrueClient(
            url=f"{settings.SUPABASE_URL}/auth/v1",
            headers={
                "apikey": settings.SUPABASE_ANON_KEY,
                "Authorization": f"Bearer {settings.SUPABASE_SERVICE_KEY}",
            },
        )
    return _supabase_auth_client


async def create_client_signup(
    email: str, password: str, name: str, company_name: str, db: AsyncSession
) -> tuple[Client, ClientUser]:
    """Atomic signup: DB records first, then Supabase Auth.
    Rollback DB if Supabase fails (per D-02, Pitfall 5)."""

    # Step 1: Create Client (tenant) in application DB
    client = Client(name=company_name, email=email, setup_status="pending")
    db.add(client)
    await db.flush()  # Get client.id without committing

    # Step 2: Create Supabase Auth user with app_metadata
    try:
        from supabase_auth.types import AdminUserAttributes

        supabase = _get_supabase_admin()
        auth_response = supabase.admin.create_user(
            AdminUserAttributes(
                email=email,
                password=password,
                email_confirm=False,  # User must verify email
                app_metadata={"client_id": client.id},
            )
        )
    except Exception as e:
        await db.rollback()
        logger.error("Supabase Auth create_user failed for %s: %s", email, e)
        raise ValueError(f"Failed to create account: {e}")

    supabase_uid = auth_response.user.id

    # Step 3: Create ClientUser bridge record
    client_user = ClientUser(
        supabase_uid=str(supabase_uid),
        client_id=client.id,
        email=email,
        name=name,
        role=ClientUserRole.OWNER.value,
    )
    db.add(client_user)
    await db.commit()

    logger.info("Client signup completed: %s (client_id=%d)", email, client.id)
    return client, client_user
